import { Eye, EyeOff, LoaderCircle } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { GoogleAuthButton } from "../components/GoogleAuthButton";
import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import { getStudentLandingPath } from "../lib/assessments";

const fieldClass = "min-h-12 w-full rounded-lg border border-indigo-200 px-4 text-base outline-none transition focus:border-primary focus:ring-4 focus:ring-indigo-100";

export function RegisterPage() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [qualification, setQualification] = useState("");
  const [interests, setInterests] = useState("");
  const [goals, setGoals] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const completedRegistration = useRef(false);

  useEffect(() => {
    if (!user || completedRegistration.current) return;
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
    const emailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
    if (!emailValid) {
      setError("Enter a valid email address.");
      return;
    }
    if (fullName.trim().length < 2) {
      setError("Enter your full name.");
      return;
    }
    if (password.length < 10 || !/[a-z]/.test(password) || !/[A-Z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 10 characters with an uppercase letter, a lowercase letter, and a number.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Your passwords do not match.");
      return;
    }
    const interestList = interests.split(",").map((interest) => interest.trim()).filter(Boolean);
    if (interestList.length === 0) {
      setError("Add at least one learning interest.");
      return;
    }
    if (qualification.trim().length < 2) {
      setError("Choose your educational qualification.");
      return;
    }
    if (goals.trim().length < 5) {
      setError("Describe a learning goal in at least 5 characters.");
      return;
    }

    setBusy(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        educational_qualification: qualification,
        learning_interests: interestList,
        learning_goals: goals.trim(),
      });
      completedRegistration.current = true;
      navigate("/assessment/initial", { replace: true });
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

  return (
    <div>
      <p className="text-sm font-bold text-primary">Start learning your way</p>
      <h2 className="mt-2 font-heading text-3xl font-bold">Create your account</h2>
      <p className="mt-2 text-slate-600">Tell us a little about your learning goals.</p>

      <form className="mt-6 space-y-4" onSubmit={handleSubmit} noValidate>
        {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
        <div>
          <label htmlFor="register-name" className="mb-1.5 block text-sm font-bold">Full name</label>
          <input id="register-name" required minLength={2} maxLength={120} autoComplete="name" value={fullName} onChange={(event) => setFullName(event.target.value)} className={fieldClass} />
        </div>
        <div>
          <label htmlFor="register-email" className="mb-1.5 block text-sm font-bold">Email address</label>
          <input id="register-email" type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} className={fieldClass} />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="register-password" className="mb-1.5 block text-sm font-bold">Password</label>
            <div className="relative">
              <input id="register-password" type={showPassword ? "text" : "password"} required minLength={10} maxLength={128} autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} className={`${fieldClass} pr-12`} />
              <button type="button" onClick={() => setShowPassword((shown) => !shown)} aria-label={showPassword ? "Hide password" : "Show password"} className="absolute right-1 top-1 grid size-10 place-items-center rounded-md text-slate-500 hover:bg-indigo-50">
                {showPassword ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-500">10+ characters with uppercase, lowercase, and a number.</p>
          </div>
          <div>
            <label htmlFor="register-confirm" className="mb-1.5 block text-sm font-bold">Confirm password</label>
            <div className="relative">
              <input id="register-confirm" type={showConfirm ? "text" : "password"} required autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} className={`${fieldClass} pr-12`} />
              <button type="button" onClick={() => setShowConfirm((shown) => !shown)} aria-label={showConfirm ? "Hide confirmation password" : "Show confirmation password"} className="absolute right-1 top-1 grid size-10 place-items-center rounded-md text-slate-500 hover:bg-indigo-50">
                {showConfirm ? <EyeOff className="size-5" /> : <Eye className="size-5" />}
              </button>
            </div>
          </div>
        </div>
        <div>
          <label htmlFor="register-qualification" className="mb-1.5 block text-sm font-bold">Educational qualification</label>
          <select id="register-qualification" required value={qualification} onChange={(event) => setQualification(event.target.value)} className={fieldClass}>
            <option value="">Select your current qualification</option>
            <option>Secondary school</option>
            <option>High school</option>
            <option>Undergraduate</option>
            <option>Postgraduate</option>
            <option>Other</option>
          </select>
        </div>
        <div>
          <label htmlFor="register-interests" className="mb-1.5 block text-sm font-bold">Learning interests</label>
          <input id="register-interests" required value={interests} onChange={(event) => setInterests(event.target.value)} placeholder="Python, data science, web development" className={fieldClass} />
          <p className="mt-1 text-xs text-slate-500">Separate interests with commas.</p>
        </div>
        <div>
          <label htmlFor="register-goals" className="mb-1.5 block text-sm font-bold">Learning goals</label>
          <textarea id="register-goals" required minLength={5} maxLength={1000} rows={3} value={goals} onChange={(event) => setGoals(event.target.value)} placeholder="What would you like to achieve?" className={`${fieldClass} resize-y py-3`} />
        </div>
        <Button type="submit" className="w-full" disabled={busy}>
          {busy && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
          {busy ? "Creating your account…" : "Create account"}
        </Button>
      </form>

      <div className="my-5 flex items-center gap-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <span className="h-px flex-1 bg-indigo-100" />
        <span>or</span>
        <span className="h-px flex-1 bg-indigo-100" />
      </div>

      <GoogleAuthButton
        label="Sign up with Google"
        onError={setError}
        onSuccessStart={() => {
          completedRegistration.current = true;
        }}
      />
      <p className="mt-5 text-center text-sm text-slate-600">
        Already have an account? <Link to="/login" className="font-bold text-primary hover:underline">Sign in</Link>
      </p>
    </div>
  );
}
