import React, { useState } from 'react'
import { NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard,
  CreditCard,
  Target,
  Wallet,
  TrendingUp,
  MessageSquare,
  Settings,
  Upload,
  Terminal,
  LogOut,
  Menu,
  X,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
  Sparkles,
} from 'lucide-react'

const baseMenuItems = [
  { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard' },
  { icon: CreditCard, label: 'Transactions', path: '/transactions' },
  { icon: Target, label: 'Budgets', path: '/budgets' },
  { icon: TrendingUp, label: 'Goals', path: '/goals' },
  { icon: Wallet, label: 'Accounts', path: '/accounts' },
  { icon: MessageSquare, label: 'AI Assistant', path: '/ai-assistant' },
  { icon: Upload, label: 'Import Statement', path: '/statements' },
]

function Sidebar({ collapsed, setCollapsed, mobileOpen, setMobileOpen }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { logout, user } = useAuth()
  const menuItems = [
    ...baseMenuItems,
    { icon: Settings, label: 'Settings', path: '/settings' },
    ...(user?.role === 'developer' ? [{ icon: Terminal, label: 'Developer Console', path: '/developer' }] : []),
  ]

  const handleLogout = () => {
    logout()
    navigate('/login')
    setMobileOpen(false)
  }

  return (
    <>
      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-40 bg-slate-950/55 backdrop-blur-[2px] lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex h-screen flex-col border-r border-slate-800 bg-slate-950 text-slate-200 shadow-2xl transition-all duration-300 ease-in-out lg:static lg:z-auto lg:translate-x-0 lg:shadow-none ${
          collapsed ? 'w-[5.25rem]' : 'w-[17rem]'
        } ${mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'} ${
          mobileOpen ? 'lg:translate-x-0' : ''
        }`}
      >
        <div className={`flex h-[76px] shrink-0 items-center border-b border-white/10 ${collapsed ? 'justify-center px-3' : 'justify-between px-5'}`}>
          <button
            type="button"
            onClick={() => navigate('/dashboard')}
            className="flex min-w-0 items-center gap-3 rounded-xl text-left outline-none focus-visible:ring-2 focus-visible:ring-indigo-400"
            title="Go to dashboard"
          >
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg shadow-indigo-950/40">
              <Wallet size={21} strokeWidth={2.2} />
            </span>
            {!collapsed && (
              <span className="min-w-0">
                <span className="block truncate text-[15px] font-bold tracking-wide text-white">PennyPilot</span>
                <span className="block text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">Expense intelligence</span>
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-2 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>
        </div>

        <div className={`shrink-0 border-b border-white/10 py-4 ${collapsed ? 'px-2' : 'px-5'}`}>
          <div className={`flex items-center gap-3 ${collapsed ? 'justify-center' : ''}`}>
            <div className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-slate-800 text-sm font-bold text-indigo-300 ring-1 ring-white/10">
              {(user?.name || user?.email || 'U').slice(0, 1).toUpperCase()}
            </div>
            {!collapsed && <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">{user?.name || 'Account'}</p>
              <p className="mt-0.5 text-xs text-slate-400">{user?.role === 'developer' ? 'Developer access' : 'Personal workspace'}</p>
            </div>}
            {!collapsed && user?.role === 'developer' && <span className="rounded-full border border-indigo-400/20 bg-indigo-400/10 px-2 py-1 text-[9px] font-bold uppercase tracking-wider text-indigo-300">Dev</span>}
          </div>
        </div>

        <nav aria-label="Main navigation" className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-3 py-5">
          {!collapsed && <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">Workspace</p>}
          <div className="space-y-1.5">
            {menuItems.map(({ icon: Icon, label, path }) => {
              const active = location.pathname === path || (path !== '/dashboard' && location.pathname.startsWith(`${path}/`))
              return (
                <NavLink
                  key={path}
                  to={path}
                  end={path === '/dashboard'}
                  onClick={() => setMobileOpen(false)}
                  title={collapsed ? label : undefined}
                  aria-label={label}
                  className={({ isActive }) => `group relative flex min-h-11 items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 ${
                    isActive
                      ? 'bg-indigo-500/15 text-white shadow-sm ring-1 ring-inset ring-indigo-400/20'
                      : 'text-slate-400 hover:bg-white/[0.06] hover:text-slate-100'
                  } ${collapsed ? 'justify-center px-0' : ''}`}
                >
                  <Icon size={19} strokeWidth={active ? 2.3 : 1.9} className={`shrink-0 ${active ? 'text-indigo-300' : 'text-slate-400 group-hover:text-slate-200'}`} />
                  {!collapsed && <span className="min-w-0 flex-1 truncate">{label}</span>}
                  {!collapsed && active && <ChevronRight size={15} className="text-indigo-300" />}
                  {collapsed && <span className="pointer-events-none absolute left-[4.6rem] z-[60] hidden whitespace-nowrap rounded-lg bg-slate-800 px-3 py-2 text-xs font-medium text-white shadow-xl group-hover:block group-focus-visible:block">{label}</span>}
                </NavLink>
              )
            })}
          </div>
          {!collapsed && user?.role === 'developer' && (
            <div className="mt-7 rounded-xl border border-indigo-400/15 bg-gradient-to-br from-indigo-500/10 to-violet-500/5 p-3">
              <div className="mb-1 flex items-center gap-2 text-xs font-semibold text-indigo-200"><Sparkles size={14} /> Agent workspace</div>
              <p className="text-[11px] leading-relaxed text-slate-400">Inspect registered tools, execution history and agent activity.</p>
            </div>
          )}
        </nav>

        <div className="shrink-0 border-t border-white/10 p-3">
          <button
            type="button"
            onClick={handleLogout}
            title={collapsed ? 'Logout' : undefined}
            className={`flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium text-slate-400 transition-colors hover:bg-rose-500/10 hover:text-rose-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-400 ${collapsed ? 'justify-center px-0' : ''}`}
          >
            <LogOut size={19} className="shrink-0" />
            {!collapsed && <span>Sign out</span>}
          </button>
        </div>
      </aside>
    </>
  )
}

export default function DashboardLayout({ children }) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const { user } = useAuth()
  const location = useLocation()
  const pageTitle = [...baseMenuItems, { label: 'Settings', path: '/settings' }, { label: 'Developer Console', path: '/developer' }]
    .find(item => item.path === location.pathname)?.label || 'Workspace'

  return (
    <div className="flex h-screen min-h-0 overflow-hidden bg-slate-50 text-slate-900">
      <Sidebar
        collapsed={sidebarCollapsed}
        setCollapsed={setSidebarCollapsed}
        mobileOpen={mobileOpen}
        setMobileOpen={setMobileOpen}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <header className="z-30 flex h-[76px] shrink-0 items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 shadow-sm backdrop-blur sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => {
                if (window.matchMedia('(min-width: 1024px)').matches) setSidebarCollapsed(value => !value)
                else setMobileOpen(true)
              }}
              className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-slate-200 bg-white text-slate-600 transition hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400"
              aria-label="Toggle sidebar"
              title="Toggle sidebar"
            >
              <span className="hidden lg:block">{sidebarCollapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}</span>
              <span className="lg:hidden"><Menu size={20} /></span>
            </button>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-900">{pageTitle}</p>
              <p className="hidden text-xs text-slate-500 sm:block">Your finances, organised and understood.</p>
            </div>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            {user?.role === 'developer' && <span className="hidden rounded-full border border-indigo-100 bg-indigo-50 px-3 py-1.5 text-[11px] font-semibold text-indigo-700 sm:inline-flex">Developer workspace</span>}
            <div className="grid h-9 w-9 place-items-center rounded-full bg-slate-900 text-xs font-bold text-white">{(user?.name || user?.email || 'U').slice(0, 1).toUpperCase()}</div>
          </div>
        </header>

        <main className="min-h-0 flex-1 overflow-y-auto overscroll-contain">
          <div className="mx-auto w-full max-w-[1600px] p-4 sm:p-6 lg:p-8">{children}</div>
        </main>
      </div>
    </div>
  )
}
