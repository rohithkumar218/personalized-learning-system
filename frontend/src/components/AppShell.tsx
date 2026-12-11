import { Link, NavLink, Outlet } from "react-router-dom";
import { BarChart3, BookOpen, BrainCircuit, BriefcaseBusiness, GraduationCap, LogOut, Menu, MessageCircle, MessageSquareText, Settings2, Sparkles, Trophy, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../auth/AuthContext";

const navItems = [
  { to: "/", label: "Platform", icon: BrainCircuit },
  { to: "/courses", label: "Courses", icon: BookOpen },
];

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [logoutError, setLogoutError] = useState("");
  const { user, ready, initializationError, logout } = useAuth();

  async function handleLogout() {
    setLogoutError("");
    try {
      await logout();
      setAccountOpen(false);
    } catch {
      setLogoutError("We could not sign you out. Please try again.");
    }
  }

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="sticky top-0 z-40 border-b border-indigo-100/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2 font-heading text-xl font-bold" aria-label="Pathwise home">
            <span className="grid size-9 place-items-center rounded-xl bg-primary text-white">
              <Sparkles className="size-5" aria-hidden="true" />
            </span>
            Pathwise
          </Link>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                    isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            {user?.role === "student" && (
              <>
                <NavLink
                  to="/learning"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Learning
                </NavLink>
                <NavLink
                  to="/chat"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Chat Buddy
                </NavLink>
                <NavLink
                  to="/leaderboard"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Leaderboard
                </NavLink>
                <NavLink
                  to="/analytics"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Analytics
                </NavLink>
                <NavLink
                  to="/feedback"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Feedback
                </NavLink>
                <NavLink
                  to="/internships"
                  className={({ isActive }) =>
                    `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                    }`
                  }
                >
                  Internships
                </NavLink>
              </>
            )}
            {user && (
              <NavLink
                to={user.role === "admin" ? "/admin" : "/dashboard"}
                className={({ isActive }) =>
                  `rounded-lg px-4 py-2 text-sm font-semibold transition-colors ${
                    isActive ? "bg-indigo-50 text-primary" : "text-slate-600 hover:bg-slate-50"
                  }`
                }
              >
                {user.role === "admin" ? "Admin" : "Dashboard"}
              </NavLink>
            )}
          </nav>

          <div className="flex items-center gap-2">
            {!ready ? (
              <span className="hidden text-sm text-slate-500 sm:inline">Restoring session…</span>
            ) : user ? (
              <div className="relative">
                <button
                  type="button"
                  className="flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-bold hover:bg-indigo-50"
                  onClick={() => setAccountOpen((open) => !open)}
                  aria-expanded={accountOpen}
                  aria-haspopup="menu"
                >
                  <span className="grid size-9 place-items-center rounded-full bg-indigo-100 text-primary">
                    {user.full_name.slice(0, 1).toUpperCase()}
                  </span>
                  <span className="hidden max-w-32 truncate sm:inline">{user.full_name}</span>
                </button>
                {accountOpen && (
                  <div role="menu" className="absolute right-0 top-12 z-50 w-52 rounded-xl border border-indigo-100 bg-white p-2 shadow-card">
                    <Link to="/profile" role="menuitem" onClick={() => setAccountOpen(false)} className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold hover:bg-indigo-50">
                      <Settings2 className="size-4" aria-hidden="true" /> Profile settings
                    </Link>
                    <button type="button" role="menuitem" onClick={() => void handleLogout()} className="flex min-h-11 w-full items-center gap-2 rounded-lg px-3 text-left text-sm font-semibold text-red-700 hover:bg-red-50">
                      <LogOut className="size-4" aria-hidden="true" /> Sign out
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="hidden items-center gap-2 sm:flex">
                <Link to="/login" className="flex min-h-11 items-center rounded-lg px-4 text-sm font-bold text-primary hover:bg-indigo-50">Sign in</Link>
                <Link to="/register" className="flex min-h-11 items-center rounded-lg bg-accent px-4 text-sm font-bold text-white hover:bg-orange-700">Get started</Link>
              </div>
            )}
            <button
              type="button"
              className="grid size-11 place-items-center rounded-lg text-ink hover:bg-indigo-50 md:hidden"
              onClick={() => setMenuOpen((open) => !open)}
              aria-expanded={menuOpen}
              aria-controls="mobile-navigation"
              aria-label={menuOpen ? "Close navigation" : "Open navigation"}
            >
              {menuOpen ? <X className="size-5" /> : <Menu className="size-5" />}
            </button>
          </div>
        </div>

        {menuOpen && (
          <nav id="mobile-navigation" className="border-t border-indigo-100 px-4 py-3 md:hidden" aria-label="Mobile navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <Icon className="size-5" aria-hidden="true" />
                  {item.label}
                </NavLink>
              );
            })}
            {user?.role === "student" && (
              <>
                <NavLink
                  to="/learning"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <GraduationCap className="size-5" aria-hidden="true" />
                  Learning
                </NavLink>
                <NavLink
                  to="/chat"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <MessageCircle className="size-5" aria-hidden="true" />
                  Chat Buddy
                </NavLink>
                <NavLink
                  to="/leaderboard"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <Trophy className="size-5" aria-hidden="true" />
                  Leaderboard
                </NavLink>
                <NavLink
                  to="/analytics"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <BarChart3 className="size-5" aria-hidden="true" />
                  Analytics
                </NavLink>
                <NavLink
                  to="/feedback"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <MessageSquareText className="size-5" aria-hidden="true" />
                  Feedback
                </NavLink>
                <NavLink
                  to="/internships"
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold ${
                      isActive ? "bg-indigo-50 text-primary" : "text-slate-600"
                    }`
                  }
                >
                  <BriefcaseBusiness className="size-5" aria-hidden="true" />
                  Internships
                </NavLink>
              </>
            )}
            {user ? (
              <>
                <NavLink to={user.role === "admin" ? "/admin" : "/dashboard"} onClick={() => setMenuOpen(false)} className="flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold text-slate-600">
                  <BarChart3 className="size-5" aria-hidden="true" />
                  {user.role === "admin" ? "Admin dashboard" : "Dashboard"}
                </NavLink>
                <Link to="/profile" onClick={() => setMenuOpen(false)} className="flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-semibold text-slate-600">
                  <Settings2 className="size-5" aria-hidden="true" /> Profile
                </Link>
                <button type="button" onClick={() => void handleLogout()} className="flex min-h-11 w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-sm font-semibold text-red-700">
                  <LogOut className="size-5" aria-hidden="true" /> Sign out
                </button>
              </>
            ) : (
              <>
                <Link to="/login" onClick={() => setMenuOpen(false)} className="block min-h-11 px-3 py-3 text-sm font-semibold text-primary">Sign in</Link>
                <Link to="/register" onClick={() => setMenuOpen(false)} className="block min-h-11 px-3 py-3 text-sm font-semibold text-primary">Create account</Link>
              </>
            )}
          </nav>
        )}
      </header>
      {(initializationError || logoutError) && (
        <div role="alert" className="border-b border-red-200 bg-red-50 px-4 py-2 text-center text-sm text-red-800">
          {initializationError ?? logoutError}
        </div>
      )}
      <Outlet />
    </div>
  );
}
