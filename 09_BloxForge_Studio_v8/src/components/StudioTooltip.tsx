import React, { useId, useState } from 'react';

interface StudioTooltipProps {
  label: string;
  shortcut?: string;
  placement?: 'top' | 'bottom';
  align?: 'center' | 'left' | 'right';
  children: React.ReactElement;
}

/**
 * Lightweight, non-intrusive accessible tooltip shown on hover or keyboard focus.
 * Zero layout shift, crisp contrast, never blocks pointer interaction on WebGL canvas.
 */
export const StudioTooltip: React.FC<StudioTooltipProps> = ({
  label,
  shortcut,
  placement = 'bottom',
  align = 'center',
  children,
}) => {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();
  const alignClass =
    align === 'right'
      ? 'right-0'
      : align === 'left'
        ? 'left-0'
        : 'left-1/2 -translate-x-1/2';

  return (
    <span
      className="relative inline-flex items-center"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
    >
      {React.cloneElement(children as React.ReactElement<Record<string, unknown>>, {
        'aria-describedby': open ? tooltipId : undefined,
      })}
      {open && (
        <span
          id={tooltipId}
          role="tooltip"
          className={`pointer-events-none absolute z-50 whitespace-nowrap rounded-md border border-slate-700 bg-[#0B0E14] px-2.5 py-1 text-[11px] font-medium text-slate-100 shadow-xl ${alignClass} ${
            placement === 'top' ? 'bottom-full mb-1.5' : 'top-full mt-1.5'
          }`}
        >
          <span>{label}</span>
          {shortcut && (
            <kbd className="ml-1.5 rounded border border-slate-600 bg-slate-800 px-1 py-0.5 font-mono text-[10px] text-amber-300">
              {shortcut}
            </kbd>
          )}
        </span>
      )}
    </span>
  );
};
