import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Command, CornerDownLeft, Search, X } from 'lucide-react';
import {
  filterStudioCommands,
  type StudioCommandDefinition,
} from '../utils/studioErgonomics';

export interface ExecutableStudioCommand extends StudioCommandDefinition {
  run: () => void;
}

interface CommandPaletteModalProps {
  open: boolean;
  commands: ExecutableStudioCommand[];
  onClose: () => void;
}

export const CommandPaletteModal: React.FC<CommandPaletteModalProps> = ({
  open,
  commands,
  onClose,
}) => {
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const filtered = useMemo(
    () => filterStudioCommands(commands, query),
    [commands, query]
  );

  useEffect(() => {
    if (!open) return;
    setQuery('');
    setActiveIndex(0);
    const id = window.setTimeout(() => {
      inputRef.current?.focus();
    }, 10);
    return () => window.clearTimeout(id);
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  if (!open) return null;

  const executeCommand = (cmd: ExecutableStudioCommand | undefined) => {
    if (!cmd) return;
    onClose();
    cmd.run();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/65 px-4 pt-[10vh]"
      role="dialog"
      aria-modal="true"
      aria-label="Quick Command Palette"
      data-testid="command-palette-modal"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="flex w-full max-w-xl flex-col overflow-hidden rounded-xl border border-slate-700 bg-[#11151E] shadow-2xl">
        {/* Search Bar */}
        <div className="flex items-center gap-2.5 border-b border-slate-800 px-4 py-3">
          <Search className="h-4 w-4 shrink-0 text-amber-400" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                e.preventDefault();
                onClose();
              } else if (e.key === 'ArrowDown') {
                e.preventDefault();
                setActiveIndex((idx) =>
                  filtered.length === 0 ? 0 : (idx + 1) % filtered.length
                );
              } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                setActiveIndex((idx) =>
                  filtered.length === 0 ? 0 : (idx - 1 + filtered.length) % filtered.length
                );
              } else if (e.key === 'Enter') {
                e.preventDefault();
                executeCommand(filtered[activeIndex]);
              }
            }}
            placeholder="Jump to any action (e.g. 9:16 Shorts, Add Character, Storm Betrayal, Export Video)..."
            aria-label="Search studio commands"
            data-testid="command-palette-input"
            className="w-full bg-transparent text-sm text-slate-100 placeholder-[#9CA3AF] focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Quick Command Palette"
            className="rounded-md p-1 text-[#9CA3AF] hover:bg-slate-800 hover:text-white focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Results List */}
        <div
          role="listbox"
          aria-label="Matching studio actions"
          className="max-h-[56vh] overflow-y-auto p-2"
        >
          {filtered.length === 0 ? (
            <div className="px-4 py-8 text-center text-xs text-[#9CA3AF]">
              No matching command for &ldquo;{query}&rdquo;. Try &ldquo;9:16&rdquo;, &ldquo;Add Character&rdquo;, &ldquo;Storm&rdquo;, or &ldquo;Export&rdquo;.
            </div>
          ) : (
            filtered.map((cmd, idx) => {
              const selected = idx === activeIndex;
              return (
                <button
                  key={cmd.id}
                  type="button"
                  role="option"
                  aria-selected={selected}
                  data-testid={`cmd-item-${cmd.id}`}
                  onMouseEnter={() => setActiveIndex(idx)}
                  onClick={() => executeCommand(cmd)}
                  className={`flex w-full items-center justify-between gap-3 rounded-lg px-3 py-2 text-left transition-colors focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:outline-none cursor-pointer ${
                    selected
                      ? 'bg-amber-500/18 text-slate-50'
                      : 'text-slate-200 hover:bg-slate-800/70'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="truncate text-xs font-semibold text-slate-100">
                        {cmd.title}
                      </span>
                      <span className="text-[11px] text-[#9CA3AF]">
                        · {cmd.category}
                      </span>
                    </div>
                    <div className="truncate text-[11px] text-[#9CA3AF]">
                      {cmd.subtitle}
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {cmd.shortcut && (
                      <kbd className="rounded border border-slate-700 bg-[#0B0E14] px-1.5 py-0.5 font-mono text-[10px] text-amber-300">
                        {cmd.shortcut}
                      </kbd>
                    )}
                    {selected && (
                      <CornerDownLeft className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Footer Hint */}
        <div className="flex items-center justify-between border-t border-slate-800 bg-[#0C0F16] px-4 py-2 text-[11px] text-[#9CA3AF]">
          <span className="inline-flex items-center gap-1.5">
            <Command className="h-3 w-3 text-amber-400" aria-hidden="true" />
            <span>↑↓ Navigate · Enter Run · Esc Close</span>
          </span>
          <span className="font-mono tabular-nums">{filtered.length} commands</span>
        </div>
      </div>
    </div>
  );
};
