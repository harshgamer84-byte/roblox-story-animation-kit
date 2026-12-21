import React, { useEffect, useRef } from 'react';
import type { AudioTrackLaneId, DeadSilenceZone } from '../types/studio';

interface AudioWaveformCanvasProps {
  laneId: AudioTrackLaneId;
  peaks: Float32Array;
  widthPx: number;
  heightPx: number;
  accentHex: string;
  dimmed: boolean;
  offsetSec: number;
  durationSec: number;
  deadSilenceZones?: DeadSilenceZone[];
}

/**
 * Renders a crisp high-DPI Canvas waveform directly inside a Cinema Timeline audio lane,
 * including subtle center baseline and hard-cutout overlay zones for BGM/SFX Dead-Silence drops.
 */
export const AudioWaveformCanvas: React.FC<AudioWaveformCanvasProps> = ({
  laneId,
  peaks,
  widthPx,
  heightPx,
  accentHex,
  dimmed,
  offsetSec,
  durationSec,
  deadSilenceZones,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const cssW = Math.max(24, Math.round(widthPx));
    const cssH = Math.max(20, Math.round(heightPx));
    const dpr = Math.min(2, window.devicePixelRatio || 1);

    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, cssW, cssH);

    const midY = cssH * 0.5;

    // Subtle center zero-crossing axis
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.12)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, midY);
    ctx.lineTo(cssW, midY);
    ctx.stroke();

    // Waveform bars sampled cleanly across pixel columns
    const barStep = 2;
    const totalBars = Math.max(1, Math.floor(cssW / barStep));
    const peakCount = peaks.length;

    ctx.fillStyle = accentHex;
    ctx.globalAlpha = dimmed ? 0.28 : 0.88;

    for (let i = 0; i < totalBars; i++) {
      const peakIdx = Math.min(
        peakCount - 1,
        Math.floor((i / totalBars) * peakCount)
      );
      const amp = peakCount > 0 ? peaks[peakIdx] : 0;
      const barH = Math.max(2, amp * (cssH - 6));
      const x = i * barStep;
      ctx.fillRect(x, midY - barH * 0.5, 1.4, barH);
    }

    // Visually zero-out BGM/SFX waveform spans inside Dead-Silence Drop zones
    if (
      (laneId === 'bgm' || laneId === 'sfx') &&
      deadSilenceZones &&
      deadSilenceZones.length > 0 &&
      durationSec > 0
    ) {
      const clipEnd = offsetSec + durationSec;
      for (const z of deadSilenceZones) {
        const overlapStart = Math.max(offsetSec, z.startSec);
        const overlapEnd = Math.min(clipEnd, z.endSec);
        if (overlapEnd <= overlapStart) continue;
        const x0 = ((overlapStart - offsetSec) / durationSec) * cssW;
        const x1 = ((overlapEnd - offsetSec) / durationSec) * cssW;
        ctx.globalAlpha = 0.86;
        ctx.fillStyle = '#0B0D12';
        ctx.fillRect(x0, 0, Math.max(2, x1 - x0), cssH);
        ctx.globalAlpha = 0.9;
        ctx.strokeStyle = '#F43F5E';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(x0, midY);
        ctx.lineTo(x1, midY);
        ctx.stroke();
      }
    }

    ctx.restore();
  }, [laneId, peaks, widthPx, heightPx, accentHex, dimmed, offsetSec, durationSec, deadSilenceZones]);

  return (
    <canvas
      ref={canvasRef}
      data-testid={`audio-waveform-${laneId}`}
      style={{ width: Math.max(24, Math.round(widthPx)), height: Math.max(20, Math.round(heightPx)) }}
      className="block pointer-events-none"
    />
  );
};
