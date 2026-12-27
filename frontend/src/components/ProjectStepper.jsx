import { Link } from 'react-router-dom'
import {
  Calculator,
  Check,
  FileDown,
  Image as ImageIcon,
  Layers,
  PenTool,
  Sparkles,
} from 'lucide-react'

const STEPS = [
  { key: 'upload', label: 'Upload & Validate', icon: ImageIcon, path: (id) => `/projects/${id}/upload` },
  { key: 'regions', label: 'Identify Regions', icon: PenTool, path: (id) => `/projects/${id}/regions` },
  { key: 'materials', label: 'Materials & Design', icon: Layers, path: (id) => `/projects/${id}/materials` },
  { key: 'preview', label: 'Preview & Compare', icon: Sparkles, path: (id) => `/projects/${id}/preview` },
  { key: 'estimate', label: 'Measure & Estimate', icon: Calculator, path: (id) => `/projects/${id}/estimate` },
  { key: 'report', label: 'PDF Report', icon: FileDown, path: (id) => `/projects/${id}/report` },
]

export default function ProjectStepper({ projectId, projectName, currentStep, completed = {} }) {
  return (
    <div className="mb-6 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Renovation Project #{projectId}
          </div>
          <h1 className="text-lg font-bold text-slate-900">{projectName}</h1>
        </div>
        <Link to="/" className="text-xs font-medium text-brand-600 hover:underline">
          ← All Projects
        </Link>
      </div>

      <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
        {STEPS.map((step, idx) => {
          const Icon = step.icon
          const isCurrent = step.key === currentStep
          const isDone = Boolean(completed[step.key])
          return (
            <Link
              key={step.key}
              to={step.path(projectId)}
              className={`flex shrink-0 items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                isCurrent
                  ? 'border-brand-600 bg-brand-600 text-white shadow-sm'
                  : isDone
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                  : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              <span
                className={`flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-bold ${
                  isCurrent
                    ? 'bg-white/20 text-white'
                    : isDone
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-200 text-slate-600'
                }`}
              >
                {isDone && !isCurrent ? <Check className="h-3 w-3" /> : idx + 1}
              </span>
              <Icon className="h-3.5 w-3.5 hidden md:block" />
              <span>{step.label}</span>
            </Link>
          )
        })}
      </div>
    </div>
  )
}
