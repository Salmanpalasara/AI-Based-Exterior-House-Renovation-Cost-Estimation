import { useState } from 'react'
import { MoveHorizontal } from 'lucide-react'

export default function BeforeAfterSlider({ beforeSrc, afterSrc, beforeLabel = 'Original', afterLabel = 'Redesigned' }) {
  const [position, setPosition] = useState(50)

  return (
    <div className="select-none">
      <div className="relative mx-auto overflow-hidden rounded-xl border border-slate-200 bg-slate-900 shadow-sm">
        <img
          src={afterSrc}
          alt={afterLabel}
          className="block max-h-[560px] w-full object-contain"
          draggable={false}
        />

        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
        >
          <img
            src={beforeSrc}
            alt={beforeLabel}
            className="block h-full w-full object-contain"
            draggable={false}
          />
        </div>

        {/* Vertical divider */}
        <div
          className="pointer-events-none absolute bottom-0 top-0 w-0.5 bg-white shadow-[0_0_8px_rgba(0,0,0,0.6)]"
          style={{ left: `${position}%` }}
        >
          <div className="absolute left-1/2 top-1/2 flex h-10 w-10 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-brand-600 text-white shadow-lg">
            <MoveHorizontal className="h-5 w-5" />
          </div>
        </div>

        {/* Labels */}
        <span className="pointer-events-none absolute left-3 top-3 rounded-md bg-slate-900/75 px-2.5 py-1 text-xs font-semibold text-white backdrop-blur-sm">
          {beforeLabel}
        </span>
        <span className="pointer-events-none absolute right-3 top-3 rounded-md bg-brand-600/90 px-2.5 py-1 text-xs font-semibold text-white backdrop-blur-sm">
          {afterLabel}
        </span>

        {/* Accessible drag range overlay */}
        <input
          type="range"
          min={0}
          max={100}
          value={position}
          onChange={(e) => setPosition(Number(e.target.value))}
          aria-label="Compare original and redesigned image"
          className="absolute inset-0 h-full w-full cursor-ew-resize opacity-0"
        />
      </div>
      <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
        <span>Drag slider horizontally to compare Before & After</span>
        <span className="font-medium text-slate-700">Split: {position}%</span>
      </div>
    </div>
  )
}
