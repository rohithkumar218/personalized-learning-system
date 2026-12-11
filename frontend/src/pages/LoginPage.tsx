import { Eye, EyeOff, LoaderCircle, ShieldCheck, GraduationCap } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { GoogleAuthButton } from "../components/GoogleAuthButton";
import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import { getStudentLandingPath } from "../lib/assessments";

type LoginPortalRole = "student" | "admin";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [portalRole, setPortalRole] = useState<LoginPortalRole>(
    location.pathname.startsWith("/admin") ? "admin" : "student",
  );
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const completedLogin = useRef(false);
  const destination = (location.state as { from?: string } | null)?.from;

  useEffect(() => {
    if (location.pathname.startsWith("/admin")) {
      setPortalRole("admin");
    }
  }, [location.pathname]);

  useEffect(() => {
    if (!user || completedLogin.current) return;
    let active = true;
    void (async () => {
      try {
        const path = user.role === "admin" ? "/admin" : await getStudentLandingPath();
        if (active) navigate(path, { replace: true });
      } catch {
        if (active) navigate("/assessment/initial", { replace: true });
      }
    })();
    return () => {
      active = false;
    };
  }, [navigate, user]);
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const authenticatedUser = await login(email.trim(), password, rememberMe, portalRole);
      completedLogin.current = true;
      const defaultPath =
        authenticatedUser.role === "admin" ? "/admin" : await getStudentLandingPath();
      const path =
        destination && authenticatedUser.role === "admin" ? destination : defaultPath;
      navigate(path, { replace: true });
    } catch (submitError) {
      setError(
        submitError instanceof ApiError
          ? submitError.message
          : "We could not reach the service. Check your connection and try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  const isAdminPortal = portalRole === "admin";

  return (
    <div>
      <div className="mb-5 grid grid-cols-2 gap-2 rounded-xl border border-indigo-100 bg-indigo-50/60 p-1.5" role="tablist" aria-label="Choose sign in portal">
        <button
          type="button"
          role="tab"
          aria-selected={!isAdminPortal}
          onClick={() => {
            setPortalRole("student");
            setError("");
          }}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-lg text-sm font-bold transition ${
            !isAdminPortal
              ? "bg-white text-primary shadow-sm"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          <GraduationCap className="size-4" aria-hidden="true" />
          Student Login
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={isAdminPortal}
          onClick={() => {
            setPortalRole("admin");
            setError("");
          }}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-lg text-sm font-bold transition ${
            isAdminPortal
              ? "bg-slate-900 text-emerald-400 shadow-sm"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          <ShieldCheck className="size-4" aria-hidden="true" />
          Admin Login
        </button>
      </div>

      <p className={`text-sm font-bold ${isAdminPortal ? "text-emerald-600" : "text-primary"}`}>
        {isAdminPortal ? "Administrator portal" : "Student portal"}
      </p>
      <h2 className="mt-2 font-heading text-3xl font-bold">
        {isAdminPortal ? "Sign in as administrator" : "Sign in to your account"}
      </h2>
      <p className="mt-2 text-slate-600">
        {isAdminPortal
          ? "Manage courses, lessons, questions, students, and platform activity."
          : "Pick up where your learning journey left off."}
      </p>
      <form className="mt-7 space-y-5" onSubmit={handleSubmit} noValidate>
        {error && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}
        <div>
          <label htmlFor="login-email" className="mb-1.5 block text-sm font-bold">
            {isAdminPortal ? "Admin email address" : "Student email address"}
          </label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder={isAdminPortal ? "admin@example.com" : "student@example.com"}
            className="min-h-12 w-full rounded-lg border border-indigo-200 px-4 text-base outline-none transition focus:border-primary focus:ring-4 focus:ring-indigo-100"
          />
        </div>
        <div>
          <label htmlFor="login-password" className="mb-1.5 block text-sm font-bold">Password</label>
          <div className="relative">
            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="min-h-12 w-full rounded-lg border border-indigo-200 px-4 pr-12 text-base outline-none transition focus:border-primary focus:ring-4 focus:ring-indigo-100"
            />
            <button
              type="button"
              onClick={() => setShowPassword((shown) => !shown)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-1 top-1 grid size-10 place-items-center rounded-md text-slate-500 hover:bg-indigo-50"
            >
              {showPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
            </button>
          </div>
        </div>
        <label className="flex min-h-11 items-center gap-3 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={rememberMe}
            onChange={(event) => setRememberMe(event.target.checked)}
            className="size-4 accent-primary"
          />
          Keep me signed in for 7 days
        </label>
        <Button type="submit" className="w-full" disabled={busy || !email.trim() || !password}>
          {busy && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
          {busy ? "Signing you in…" : isAdminPortal ? "Sign in to Admin Dashboard" : "Sign in as Student"}
        </Button>
      </form>

      {!isAdminPortal && (
        <>
          <div className="my-5 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <span className="h-px flex-1 bg-indigo-100" />
            <span>or</span>
            <span className="h-px flex-1 bg-indigo-100" />
          </div>

          <GoogleAuthButton
            label="Continue with Google"
            rememberMe={rememberMe}
            onError={setError}
            onSuccessStart={() => {
              completedLogin.current = true;
            }}
          />

          <p className="mt-6 text-center text-sm text-slate-600">
            New to Pathwise? <Link to="/register" className="font-bold text-primary hover:underline">Create a student account</Link>
          </p>
        </>
      )}
    </div>
  );
}
