"""Build and run the local Windows workbench, with per-checkout shutdown."""

import argparse
import asyncio
from contextlib import contextmanager, suppress
import errno
from http.client import HTTPConnection, HTTPException
import json
import msvcrt
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
from time import monotonic, sleep

from run import ROOT, load_environment, make_server


HOST = "127.0.0.1"
WEB = Path("src/apps/web")
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
RUNTIME = ROOT / "data" / "windows-launcher"
INSTANCE = RUNTIME / "instance.json"
READY = RUNTIME / "ready"
STOP = RUNTIME / "stop"
LOG = RUNTIME / "server.log"


@contextmanager
def try_lock(name: str):
    with (RUNTIME / name).open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            if error.errno not in {errno.EACCES, errno.EAGAIN}:
                raise
            yield False
            return
        try:
            yield True
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def server_running() -> bool:
    with try_lock("server.lock") as acquired:
        return not acquired


def read_instance():
    if not INSTANCE.is_file():
        return None
    return json.loads(INSTANCE.read_text(encoding="ascii"))


def write_instance(instance: dict) -> None:
    temporary = INSTANCE.with_suffix(".tmp")
    temporary.write_text(json.dumps(instance), encoding="ascii")
    temporary.replace(INSTANCE)


def configure_environment() -> None:
    external_secret = "HOST_SECRET" in os.environ
    load_environment()
    if not external_secret and not os.environ.get("HOST_SECRET"):
        env_file = ROOT / ".env"
        template = env_file if env_file.is_file() else ROOT / ".env.example"
        lines = template.read_text(encoding="utf-8-sig").splitlines()
        secret = secrets.token_urlsafe(32)
        setting = f"HOST_SECRET={secret}"
        for index, line in enumerate(lines):
            if line.strip().partition("=")[:2] == ("HOST_SECRET", "="):
                lines[index] = setting
                break
        else:
            lines.append(setting)
        env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.environ["HOST_SECRET"] = secret
        load_environment()
        print("已在项目根目录的 .env 中生成本地主持密钥。", flush=True)
    if len(os.environ.get("HOST_SECRET", "").encode()) < 32:
        raise RuntimeError("HOST_SECRET 至少需要 32 字节。请修正环境变量或项目根目录 .env 后重试。")
    if os.environ.get("APP_ENV") == "production":
        raise RuntimeError("一键启动使用本机 HTTP。请为本地体验设置 APP_ENV=development。")


def check_port(port: int) -> None:
    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind((HOST, port))
        except OSError as error:
            if error.winerror not in {10013, 10048}:
                raise
            alternate = 8010 if port != 8010 else 8011
            raise RuntimeError(
                f"端口 {port} 已被占用或由 Windows 保留。"
                f"请尝试 START.bat {alternate}，或在释放端口后重试。"
            ) from error


def prepare_dependencies() -> None:
    node = shutil.which("node.exe")
    npm = shutil.which("npm.cmd")
    if node is None or npm is None:
        raise RuntimeError("需要 Node.js 22.12+ 和 npm。安装后请重新打开终端再运行 START.bat。")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    if tuple(map(int, version.lstrip("v").split(".")[:2])) < (22, 12):
        raise RuntimeError(f"当前 Node.js 为 {version}，需要 22.12 或更高版本。")
    print("正在检查 Python 和前端依赖…", flush=True)
    if not VENV_PYTHON.is_file():
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
    if subprocess.run([
        str(VENV_PYTHON), "-c", "import sys; sys.exit(sys.version_info < (3, 11))",
    ]).returncode:
        raise RuntimeError("项目 .venv 无法运行 Python 3.11+。请重命名 .venv 后重试以重建环境。")
    subprocess.run([
        str(VENV_PYTHON), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
        "-r", "src/apps/server/requirements.txt",
    ], check=True)
    npm_web = [npm, "--prefix", str(WEB)]
    if subprocess.run(
        [*npm_web, "ls", "--all", "--include=dev", "--silent"],
        stdout=subprocess.DEVNULL,
    ).returncode:
        subprocess.run([*npm_web, "ci", "--include=dev"], check=True)
    print("正在构建正式工作台…", flush=True)
    subprocess.run([*npm_web, "run", "build"], check=True)


def marker_matches(path: Path, instance_id: str) -> bool:
    return path.is_file() and path.read_text(encoding="ascii") == instance_id


async def serve_workbench(port: int, instance_id: str) -> None:
    server = make_server(HOST, port, local_instance=instance_id)
    server.config.timeout_graceful_shutdown = 5

    async def watch_stop():
        while not marker_matches(STOP, instance_id):
            if server.started and not marker_matches(READY, instance_id):
                READY.write_text(instance_id, encoding="ascii")
            await asyncio.sleep(0.2)
        server.should_exit = True

    watcher = asyncio.create_task(watch_stop())
    try:
        await server.serve()
    finally:
        watcher.cancel()
        with suppress(asyncio.CancelledError):
            await watcher


def serve(instance_id: str) -> None:
    with try_lock("server.lock") as acquired:
        instance = read_instance()
        if acquired and instance and instance["id"] == instance_id and not marker_matches(STOP, instance_id):
            load_environment()
            asyncio.run(serve_workbench(instance["port"], instance_id))


def http_ready(port: int) -> bool:
    connection = HTTPConnection(HOST, port, timeout=1)
    try:
        connection.request("GET", "/api/v1/health")
        response = connection.getresponse()
        if response.status != 200 or json.loads(response.read()).get("status") != "ok":
            return False
        connection.request("GET", "/")
        response = connection.getresponse()
        return response.status == 200 and b'id="root"' in response.read()
    except (OSError, HTTPException, ValueError):
        return False
    finally:
        connection.close()


def wait_for_workbench(instance: dict, process=None) -> None:
    port = instance["port"]
    end = monotonic() + 30
    while monotonic() < end:
        if process is not None and process.poll() is not None:
            check_port(port)
            break
        if marker_matches(READY, instance["id"]) and server_running() and http_ready(port):
            return
        sleep(0.2)
    raise RuntimeError(f"工作台未就绪。请查看日志：{LOG}")


def open_workbench(instance: dict) -> None:
    port = instance["port"]
    url = f"http://{HOST}:{port}/"
    print(f"Rehearsal 工作台已就绪：{url}")
    target = url
    if instance.get("startup_login") == 1:
        load_environment()
        secret = os.getenv("HOST_SECRET", "")
        if len(secret.encode()) >= 32:
            sys.path.insert(0, str(ROOT / "src" / "apps" / "server"))
            from rehearsal.launch_ticket import LocalLaunch

            ticket = LocalLaunch(instance["id"], port).mint(secret)
            target = f"{url}#launch={ticket}"
    else:
        print("当前实例使用手动主持登录。停止后重新启动即可使用本机免输密钥登录。")
    try:
        os.startfile(target)
    except OSError:
        print("未能打开默认浏览器。请再次双击 START.bat，或手动访问上述地址并登录。")


def start(requested_port: int | None) -> None:
    if server_running():
        instance = read_instance()
        if instance is None:
            raise RuntimeError(f"无法读取当前服务记录。请查看日志：{LOG}")
        port = instance["port"]
        if requested_port is not None and requested_port != port:
            raise RuntimeError(f"本项目已在端口 {port} 运行。请先执行 STOP.bat，再使用其他端口启动。")
        wait_for_workbench(instance)
        open_workbench(instance)
        return

    configure_environment()
    try:
        port = requested_port if requested_port is not None else int(os.getenv("APP_PORT", "8000"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError as error:
        raise RuntimeError("端口必须是 1 到 65535 的整数。例如 START.bat 8010。") from error
    check_port(port)
    prepare_dependencies()
    check_port(port)

    instance = {"id": secrets.token_hex(16), "port": port, "startup_login": 1}
    write_instance(instance)
    print(f"正在启动本机服务。日志：{LOG}", flush=True)
    with LOG.open("wb") as log:
        process = subprocess.Popen(
            [str(VENV_PYTHON), "-u", str(Path(__file__).resolve()), "serve", instance["id"]],
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    try:
        wait_for_workbench(instance, process)
    except (RuntimeError, KeyboardInterrupt):
        STOP.write_text(instance["id"], encoding="ascii")
        raise
    open_workbench(instance)


def stop() -> None:
    instance = read_instance()
    if instance:
        # Only the worker launched for this checkout and instance ID reads this request.
        STOP.write_text(instance["id"], encoding="ascii")
    if not server_running():
        print("本项目的一键启动服务当前未运行。")
        return
    if instance is None:
        raise RuntimeError(f"无法读取当前服务记录。请查看日志：{LOG}")
    end = monotonic() + 15
    while server_running():
        if monotonic() >= end:
            raise RuntimeError(f"已请求停止，服务尚未退出。请查看日志：{LOG}")
        sleep(0.2)
    print(f"已停止本项目在端口 {instance['port']} 的服务。")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start").add_argument("port", nargs="?", type=int)
    commands.add_parser("stop")
    commands.add_parser("serve").add_argument("instance_id")
    args = parser.parse_args()

    os.chdir(ROOT)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    try:
        if args.command == "serve":
            serve(args.instance_id)
            return 0
        with try_lock("launcher.lock") as acquired:
            if not acquired:
                raise RuntimeError("本项目的启动或停止操作正在执行，请稍后重试。")
            if args.command == "start":
                start(args.port)
            else:
                stop()
    except subprocess.CalledProcessError as error:
        print(f"启动失败：依赖安装或前端构建失败（退出码 {error.returncode}）。"
              "请检查上方输出及 npm/PyPI 网络连接后重试。", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Rehearsal：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
