import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Heart, MessageCircle, Share2 } from 'lucide-react';
import type { CaptionCue } from '../types/studio';
import {
  ASPECT_RATIO_PRESETS,
  computeActiveFrameRect,
  computePopWordCaption,
  type AspectRatioPreset,
} from '../utils/videoExportEngine';

interface ViewportFramingOverlayProps {
  aspectPreset: AspectRatioPreset;
  showThirdsGrid: boolean;
  showSafeZones: boolean;
  activeCue: CaptionCue | null;
  currentTimeSec: number;
  burnInCaptions: boolean;
  dockOpen: boolean;
}

export const ViewportFramingOverlay: React.FC<ViewportFramingOverlayProps> = ({
  aspectPreset,
  showThirdsGrid,
  showSafeZones,
  activeCue,
  currentTimeSec,
  burnInCaptions,
  dockOpen,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [size, setSize] = useState<{ w: number; h: number }>({ w: 1200, h: 720 });

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const update = () => {
      setSize({
        w: el.clientWidth || 1200,
        h: el.clientHeight || 720,
      });
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const frame = useMemo(
    () => computeActiveFrameRect(size.w, size.h, aspectPreset),
    [size.w, size.h, aspectPreset]
  );

  const popCaption = useMemo(
    () => (activeCue ? computePopWordCaption(activeCue, currentTimeSec) : null),
    [activeCue, currentTimeSec]
  );

  const isVertical = aspectPreset === '9:16';
  const presetSpec = ASPECT_RATIO_PRESETS[aspectPreset];
  const rightBarW = Math.max(0, size.w - (frame.x + frame.width));
  const bottomBarH = Math.max(0, size.h - (frame.y + frame.height));

  // Scale preview caption font size proportionally to active frame width so 9:16 & 16:9 match burn-in
  const captionFontPx = Math.round(
    isVertical
      ? Math.max(15, Math.min(30, frame.width * 0.064))
      : Math.max(17, Math.min(34, frame.width * 0.032))
  );

  return (
    <div
      ref={containerRef}
      data-testid="viewport-framing-overlay"
      className="pointer-events-none absolute inset-0 z-10 overflow-hidden select-none"
    >
      {/* Letterbox / Pillarbox Dark Framing Masks */}
      {frame.masked && (
        <>
          {frame.y > 0 && (
            <div
              data-testid="framing-mask-top"
              style={{ top: 0, left: 0, right: 0, height: frame.y }}
              className="absolute bg-[#05070B]/88"
            />
          )}
          {bottomBarH > 0 && (
            <div
              data-testid="framing-mask-bottom"
              style={{ bottom: 0, left: 0, right: 0, height: bottomBarH }}
              className="absolute bg-[#05070B]/88"
            />
          )}
          {frame.x > 0 && (
            <div
              data-testid="framing-mask-left"
              style={{ top: frame.y, left: 0, width: frame.x, height: frame.height }}
              className="absolute bg-[#05070B]/88"
            />
          )}
          {rightBarW > 0 && (
            <div
              data-testid="framing-mask-right"
              style={{
                top: frame.y,
                left: frame.x + frame.width,
                width: rightBarW,
                height: frame.height,
              }}
              className="absolute bg-[#05070B]/88"
            />
          )}
        </>
      )}

      {/* Active Render Frame Box */}
      <div
        data-testid="active-render-frame"
        style={{
          left: frame.x,
          top: frame.y,
          width: frame.width,
          height: frame.height,
        }}
        className={`absolute overflow-hidden ${
          frame.masked ? 'border border-amber-400/50 shadow-[0_0_0_1px_rgba(0,0,0,0.85)]' : ''
        }`}
      >
        {/* Subtle Corner Frame Label (unboxed quiet text) */}
        {frame.masked && (
          <div className="absolute bottom-2 left-2.5 z-20 font-mono text-[10px] font-medium text-amber-300/80 drop-shadow">
            {presetSpec.shortLabel} · {presetSpec.defaultResolution.replace('x', '×')}
          </div>
        )}

        {/* Optional Rule-of-Thirds Composition Grid */}
        {showThirdsGrid && (
          <div data-testid="thirds-grid-overlay" className="absolute inset-0">
            <div className="absolute top-0 bottom-0 left-1/3 w-px bg-white/22" />
            <div className="absolute top-0 bottom-0 left-2/3 w-px bg-white/22" />
            <div className="absolute left-0 right-0 top-1/3 h-px bg-white/22" />
            <div className="absolute left-0 right-0 top-2/3 h-px bg-white/22" />
          </div>
        )}

        {/* Toggleable YouTube Shorts / TikTok Safe-Zone Overlay */}
        {showSafeZones && (
          <div data-testid="safe-zone-overlay" className="absolute inset-0">
            {/* Top Search / Status Chrome Zone */}
            <div
              className="absolute inset-x-0 top-0 border-b border-dashed border-rose-400/50 bg-rose-500/10 flex items-end justify-center pb-1"
              style={{ height: isVertical ? '10%' : '8%' }}
            >
              <span className="font-mono text-[9px] font-semibold uppercase tracking-wider text-rose-200/90">
                Top UI Unsafe Zone
              </span>
            </div>

            {/* Right-Side Shorts / TikTok Action Buttons Rail */}
            {isVertical && (
              <div
                className="absolute right-0 border-l border-y border-dashed border-rose-400/55 bg-rose-500/12 flex flex-col items-center justify-center gap-3 px-1"
                style={{ top: '48%', height: '34%', width: '17%' }}
              >
                <Heart className="h-3.5 w-3.5 text-rose-200/80" />
                <MessageCircle className="h-3.5 w-3.5 text-rose-200/80" />
                <Share2 className="h-3.5 w-3.5 text-rose-200/80" />
                <span className="font-mono text-[8px] font-semibold uppercase tracking-tight text-rose-200/90 text-center leading-tight">
                  UI Rail
                </span>
              </div>
            )}

            {/* Bottom Description / Handle Unsafe Zone */}
            <div
              className="absolute inset-x-0 bottom-0 border-t border-dashed border-rose-400/55 bg-rose-500/12 flex items-start justify-center pt-1.5"
              style={{ height: isVertical ? '18%' : '12%' }}
            >
              <span className="font-mono text-[9px] font-semibold uppercase tracking-wider text-rose-200/90">
                {isVertical ? 'Shorts Title, Handle & Progress Bar' : 'Bottom Player Scrubber Zone'}
              </span>
            </div>

            {/* Optimal 70% Y Viral Caption Band */}
            <div
              className="absolute inset-x-2 border border-dashed border-emerald-400/65 bg-emerald-400/8 flex items-start justify-end px-2 py-0.5"
              style={{
                top: isVertical ? '64%' : '76%',
                height: isVertical ? '12%' : '11%',
                right: isVertical ? '18%' : '8px',
              }}
            >
              <span className="font-mono text-[9px] font-semibold uppercase tracking-wider text-emerald-300/95">
                {isVertical ? 'Optimal 70% Y Caption Band' : 'Subtitle Safe Band'}
              </span>
            </div>
          </div>
        )}

        {/* Live Pop-Word Caption & Top Chapter Badge Preview Overlay */}
        {popCaption && burnInCaptions && (
          <>
            {popCaption.chapterBadge && (
              <div
                data-testid="timeline-chapter-badge"
                style={{
                  top: isVertical ? '11.5%' : frame.masked ? '8%' : '62px',
                }}
                className="absolute inset-x-3 z-20 flex justify-center"
              >
                <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-[#0B0D12]/80 px-3 py-1 shadow-lg">
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ backgroundColor: popCaption.accentColor }}
                  />
                  <span className="text-[10px] font-extrabold uppercase tracking-[0.14em] text-[#F8FAFC] whitespace-nowrap">
                    {popCaption.chapterBadge}
                  </span>
                </div>
              </div>
            )}

            {popCaption.words.length > 0 && (
              <div
                data-testid="timeline-subtitle-overlay"
                style={{
                  top: isVertical
                    ? '70%'
                    : frame.masked
                      ? '82%'
                      : dockOpen
                        ? '56%'
                        : '82%',
                  transform: 'translateY(-50%)',
                }}
                className="absolute inset-x-4 z-20 flex flex-col items-center text-center"
              >
                {popCaption.speaker && (
                  <div
                    className="mb-0.5 font-sans text-[11px] font-extrabold uppercase tracking-[0.14em]"
                    style={{
                      color: popCaption.accentColor,
                      textShadow:
                        '-1.5px -1.5px 0 #000, 1.5px -1.5px 0 #000, -1.5px 1.5px 0 #000, 1.5px 1.5px 0 #000',
                    }}
                  >
                    {popCaption.speaker}
                  </div>
                )}

                <div
                  className="flex max-w-[92%] flex-wrap items-center justify-center gap-x-2 gap-y-0.5 leading-tight"
                  style={{ fontSize: `${captionFontPx}px` }}
                >
                  {popCaption.words.map((word, idx) => {
                    const isActive = idx === popCaption.activeWordIndex;
                    return (
                      <span
                        key={`${word}-${idx}`}
                        data-active-word={isActive ? 'true' : 'false'}
                        className="inline-block font-black uppercase tracking-tight transition-transform duration-75"
                        style={{
                          color: isActive ? popCaption.accentColor : '#FFFFFF',
                          transform: isActive ? `scale(${popCaption.wordPopScale})` : 'scale(1)',
                          WebkitTextStroke: `${Math.max(1.5, captionFontPx * 0.08)}px #000000`,
                          paintOrder: 'stroke fill',
                          textShadow:
                            '0 3px 6px rgba(0,0,0,0.92), -2px -2px 0 #000, 2px -2px 0 #000, -2px 2px 0 #000, 2px 2px 0 #000',
                        }}
                      >
                        {word}
                      </span>
                    );
                  })}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};
