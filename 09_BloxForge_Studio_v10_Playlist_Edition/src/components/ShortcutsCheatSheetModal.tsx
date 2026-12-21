import React, { useEffect } from 'react';
import { Keyboard, X } from 'lucide-react';
import { STUDIO_SHORTCUT_GROUPS } from '../utils/studioErgonomics';

interface ShortcutsCheatSheetModalProps {
  open: boolean;
  onClose: () => void;
}

export const ShortcutsCheatSheetModal: React.FC<ShortcutsCheatSheetModalProps> = ({
  open,
  onClose,
}) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 px-4 py-6"
      role="dialog"
      aria-modal="true"
      aria-label="Keyboard Shortcuts Cheat Sheet"
      data-testid="shortcuts-cheatsheet-modal"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-3xl overflow-hidden rounded-xl border border-slate-700 bg-[#11151E] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Keyboard className="h-4 w-4 text-amber-400" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-slate-100">
              BloxForge Studio Keyboard Shortcuts
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Keyboard Shortcuts Cheat Sheet"
            className="rounded-md p-1.5 text-[#9CA3AF] hover:bg-slate-800 hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid max-h-[72vh] grid-cols-1 gap-5 overflow-y-auto p-5 sm:grid-cols-2">
          {STUDIO_SHORTCUT_GROUPS.map((group) => (
            <section
              key={group.id}
              aria-label={group.title}
              className="space-y-2 border-b border-slate-800/80 pb-4 sm:border-b-0 sm:pb-0"
            >
              <h3 className="text-xs font-semibold text-amber-300">
                {group.title}
              </h3>
              <ul className="space-y-1.5">
                {group.items.map((item) => (
                  <li
                    key={`${group.id}-${item.action}`}
                    className="flex items-center justify-between gap-3 py-1 text-xs"
                  >
                    <span className="text-slate-200">{item.action}</span>
                    <span className="flex shrink-0 items-center gap-1">
                      {item.keys.map((k) => (
                        <kbd
                          key={k}
                          className="rounded border border-slate-700 bg-[#0B0E14] px-1.5 py-0.5 font-mono text-[10px] font-medium text-amber-200"
                        >
                          {k}
                        </kbd>
                      ))}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>

        <div className="flex items-center justify-between border-t border-slate-800 bg-[#0C0F16] px-5 py-2.5 text-[11px] text-[#9CA3AF]">
          <span>Press <kbd className="rounded border border-slate-700 bg-[#141821] px-1 py-0.5 font-mono text-[10px] text-amber-300">?</kbd> anytime to toggle this guide or <kbd className="rounded border border-slate-700 bg-[#141821] px-1 py-0.5 font-mono text-[10px] text-amber-300">Ctrl+K</kbd> to search commands.</span>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md bg-slate-800 px-3 py-1 text-xs font-medium text-slate-100 hover:bg-slate-700 focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};
