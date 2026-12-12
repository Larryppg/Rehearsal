# 首页与四人路演 · A15.7

在 [离线文件](../../product/interactive/Rehearsal.html) 点「看 60 秒演示」，也可从本机首页或 /demo 观看。主故事用字幕播放，不使用音频。星际六视角位于「自由探索」，直达 /demo?explore。

| 演示时刻 | 画面 | 来源 |
| --- | --- | --- |
| 入口 | [首页](home.png) | 本机 Edge · 1280×720 |
| 34 秒 | [B 的候场稿](script.png) | 站内模拟，划去例子，保留签到规则 |
| 43 秒 | [D 的最后一票](decision.png) | 断网单文件 · 1366×768 |
| 42 秒 | [手机接管](mobile.png) | 断网单文件 · 390×844 模拟视口 |
| 60 秒 | [复盘](result.png) | 模拟结果，非实测 |

按空格暂停或继续，Esc 退出并恢复入口焦点。更多菜单中可接管或重试。第 48 秒导览模拟 D 同意，手动接管后第 50 秒未投票则到期。拒绝、撤回和过期都走保留原稿的模拟结局，未使用成功分支的 09:58。团队排练仍需主持登录。浏览器测试不代替真人首次理解度或 A21 实测。

复现时先构建和导出，再在仓库根目录、Windows 虚拟环境中运行以下命令。设置 UX_CAPTURE=1 可刷新页面截图。

~~~powershell
node src/apps/web/standalone/export-demo.mjs
npm.cmd --prefix src/apps/web run build
python -m pytest src/tests/e2e/test_a15_5.py src/tests/e2e/test_a15_6.py src/tests/e2e/test_a15_7.py src/tests/e2e/test_a15_2.py -q --browser-channel msedge
python src/scripts/validate_bundle.py
git diff --check
~~~
