import type { ReactNode } from "react";

type WorkspaceLink = {
  href: string;
  label: string;
};

type WorkspaceFrameProps = {
  eyebrow: string;
  title: string;
  description: string;
  source: "live" | "fallback";
  navItems: WorkspaceLink[];
  children: ReactNode;
  compactRail?: boolean;
};

export function WorkspaceFrame({
  eyebrow,
  title,
  description,
  source,
  navItems,
  children,
  compactRail = false,
}: WorkspaceFrameProps) {
  return (
    <main className="workspace-shell">
      <aside className={`workspace-rail${compactRail ? " compact-rail" : ""}`}>
        <div className="brand-block">
          <p className="eyebrow">{eyebrow}</p>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>

        <div className="rail-meta">
          <span className={`source-badge ${source === "live" ? "source-badge-live" : ""}`}>
            {source === "live" ? "已连接后端" : "演示数据"}
          </span>
          <p>
            {source === "live"
              ? "当前页面正在读取真实接口返回的数据。"
              : "当前页面在使用本地回退数据，方便先把界面和结构跑起来。"}
          </p>
        </div>

        <nav className="section-nav" aria-label="Workspace sections">
          {navItems.map((item) => (
            <a key={item.href} href={item.href}>
              {item.label}
            </a>
          ))}
        </nav>
      </aside>

      <section className="workspace-main">{children}</section>
    </main>
  );
}
