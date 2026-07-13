import type { ReactNode } from 'react';

interface PanelProps {
  title?: ReactNode;
  icon?: ReactNode;
  actions?: ReactNode;
  className?: string;
  bodyClassName?: string;
  children: ReactNode;
  // Forwarded so panels keep their existing data-testid / data-* attributes.
  [key: `data-${string}`]: string | undefined;
}

// Consistent panel shell: sheened surface, iconized header, optional right-side
// actions. Purely presentational — callers pass their own data-testid through.
export function Panel({
  title,
  icon,
  actions,
  className = '',
  bodyClassName = '',
  children,
  ...rest
}: PanelProps) {
  return (
    <section className={`panel flex min-h-0 flex-col ${className}`} {...rest}>
      {(title || actions) && (
        <div className="panel-header">
          {icon && <span className="text-text-dim/80">{icon}</span>}
          {title && <span className="panel-title flex-1">{title}</span>}
          {actions}
        </div>
      )}
      <div className={`min-h-0 flex-1 ${bodyClassName}`}>{children}</div>
    </section>
  );
}
