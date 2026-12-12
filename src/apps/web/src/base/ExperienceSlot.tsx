import { Component, Suspense, useEffect, useState, type ReactNode } from 'react';
import { api } from './api';

export type ExperienceFlag = 'ENABLE_C_ENHANCED_CONSOLE' | 'ENABLE_C_REPLAY_STUDIO' | 'ENABLE_C_COMPARISON';
type Flags = Partial<Record<ExperienceFlag, boolean>>;
type Slot = { children: ReactNode; fallback?: ReactNode };
let request: Promise<Flags | null> | undefined;

function Fallback({ fallback }: Pick<Slot, 'fallback'>) {
  return <><p className="alert" role="status">增强视图暂时不可用，已切回基础界面。</p>{fallback}</>;
}

class Boundary extends Component<Slot, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed ? <Fallback fallback={this.props.fallback} /> : this.props.children;
  }
}

// Scope failures to a single panel. Keep the connection, media controls and basic actions mounted.
export function ExperienceSlot({ flag, children, fallback = null }: Slot & { flag: ExperienceFlag }) {
  const [flags, setFlags] = useState<Flags | null>();
  useEffect(() => {
    let current = true;
    request ??= api<Flags>('/experience/flags').catch(() => null);
    void request.then(value => { if (current) setFlags(value); });
    return () => { current = false; };
  }, []);
  if (flags === null) return <Fallback fallback={fallback} />;
  if (flags?.[flag] !== true) return fallback;
  return <Boundary fallback={fallback}><Suspense fallback={fallback}>{children}</Suspense></Boundary>;
}
