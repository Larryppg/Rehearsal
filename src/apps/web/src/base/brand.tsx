import type { ReactNode } from 'react';

export function Brand() {
  return <a className="brand" href="/" aria-label="Rehearsal 工作台">
    <span className="brand-mark" aria-hidden="true">
      <i /><i /><i /><i /><i />
    </span>
    <span>Rehearsal</span>
  </a>;
}

export function Header({ children }: { children?: ReactNode }) {
  return <header className="topbar"><Brand /><div className="topbar-end">{children}</div></header>;
}
