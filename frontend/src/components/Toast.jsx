import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

export default function Toast({ message, type = 'success', onClose }) {
  if (!message) return null
  const styles = {
    success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
    error: 'border-rose-200 bg-rose-50 text-rose-900',
    info: 'border-blue-200 bg-blue-50 text-blue-900',
  }
  const Icon = type === 'error' ? AlertCircle : type === 'info' ? Info : CheckCircle2

  return (
    <div
      className={`fixed bottom-5 right-5 z-50 flex max-w-md items-start gap-2.5 rounded-xl border p-3.5 shadow-lg ${
        styles[type] || styles.info
      }`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <p className="text-sm font-medium leading-snug">{message}</p>
      {onClose && (
        <button onClick={onClose} className="ml-2 rounded p-0.5 opacity-70 hover:opacity-100">
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}
