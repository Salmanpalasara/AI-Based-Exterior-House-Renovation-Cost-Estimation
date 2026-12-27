import { Link, useLocation } from 'react-router-dom'
import { Building2, Calculator, FolderKanban, Layers, PlusCircle } from 'lucide-react'

export default function Navbar() {
  const location = useLocation()

  const navItem = (to, label, Icon) => {
    const active = to === '/' ? location.pathname === '/' : location.pathname.startsWith(to)
    return (
      <Link
        to={to}
        className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
          active
            ? 'bg-brand-50 text-brand-700'
            : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
        }`}
      >
        <Icon className="h-4 w-4" />
        <span className="hidden sm:inline">{label}</span>
      </Link>
    )
  }

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
            <Building2 className="h-5 w-5" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-bold text-slate-900 sm:text-base">
              FacadeAI <span className="font-normal text-slate-400">|</span>{' '}
              <span className="text-terracotta-500">Exterior Studio</span>
            </div>
            <div className="hidden text-[11px] font-medium text-slate-500 sm:block">
              AI-Based Exterior House Renovation & Cost Estimation
            </div>
          </div>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-2">
          {navItem('/', 'Projects', FolderKanban)}
          {navItem('/catalogue', 'Materials', Layers)}
          {navItem('/calculator', 'Calculator', Calculator)}
          <Link to="/projects/new" className="btn-primary ml-1 !py-2 !px-3 text-xs sm:text-sm">
            <PlusCircle className="h-4 w-4" />
            <span className="hidden sm:inline">New Project</span>
          </Link>
        </nav>
      </div>
    </header>
  )
}
