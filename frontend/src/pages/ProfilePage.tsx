import { LoaderCircle } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";

const inputClass = "min-h-12 w-full rounded-lg border border-indigo-200 px-4 text-base outline-none transition focus:border-primary focus:ring-4 focus:ring-indigo-100";

export function ProfilePage() {
  const { user, updateProfile, changePassword } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [qualification, setQualification] = useState(user?.profile.educational_qualification ?? "");
  const [interests, setInterests] = useState(user?.profile.learning_interests.join(", ") ?? "");
  const [goals, setGoals] = useState(user?.profile.learning_goals ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSaving(true);
    try {
      await updateProfile({
        full_name: fullName.trim(),
        educational_qualification: qualification.trim(),
        learning_interests: interests.split(",").map((item) => item.trim()).filter(Boolean),
        learning_goals: goals.trim(),
      });
      setMessage("Your profile has been updated.");
    } catch (saveError) {
      setError(saveError instanceof ApiError ? saveError.message : "Could not update your profile.");
    } finally {
      setSaving(false);
    }
  }

  async function savePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSaving(true);
    try {
      await changePassword(currentPassword, newPassword);
      setMessage("Password updated. Sign in again with your new password.");
    } catch (saveError) {
      setError(saveError instanceof ApiError ? saveError.message : "Could not update your password.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-3xl px-4 py-10 sm:px-6">
      <p className="text-sm font-bold text-primary">Account settings</p>
      <h1 className="mt-1 font-heading text-4xl font-bold">Your profile</h1>
      <p className="mt-2 text-slate-600">{user?.email}</p>
      {message && <p role="status" className="mt-5 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">{message}</p>}
      {error && <p role="alert" className="mt-5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}

      <form onSubmit={saveProfile} className="mt-7 space-y-5 rounded-2xl border border-indigo-100 bg-white p-6">
        <h2 className="font-heading text-2xl font-bold">Learning profile</h2>
        <div>
          <label htmlFor="profile-name" className="mb-1.5 block text-sm font-bold">Full name</label>
          <input id="profile-name" required minLength={2} maxLength={120} value={fullName} onChange={(event) => setFullName(event.target.value)} className={inputClass} />
        </div>
        <div>
          <label htmlFor="profile-qualification" className="mb-1.5 block text-sm font-bold">Educational qualification</label>
          <input id="profile-qualification" required minLength={2} maxLength={120} value={qualification} onChange={(event) => setQualification(event.target.value)} className={inputClass} />
        </div>
        <div>
          <label htmlFor="profile-interests" className="mb-1.5 block text-sm font-bold">Learning interests</label>
          <input id="profile-interests" required value={interests} onChange={(event) => setInterests(event.target.value)} className={inputClass} />
        </div>
        <div>
          <label htmlFor="profile-goals" className="mb-1.5 block text-sm font-bold">Learning goals</label>
          <textarea id="profile-goals" required minLength={5} maxLength={1000} rows={3} value={goals} onChange={(event) => setGoals(event.target.value)} className={`${inputClass} py-3`} />
        </div>
        <Button type="submit" disabled={saving}>
          {saving && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
          Save profile
        </Button>
      </form>

      <form onSubmit={savePassword} className="mt-6 space-y-5 rounded-2xl border border-indigo-100 bg-white p-6">
        <h2 className="font-heading text-2xl font-bold">Change password</h2>
        <div>
          <label htmlFor="current-password" className="mb-1.5 block text-sm font-bold">Current password</label>
          <input id="current-password" type="password" autoComplete="current-password" required value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} className={inputClass} />
        </div>
        <div>
          <label htmlFor="new-password" className="mb-1.5 block text-sm font-bold">New password</label>
          <input id="new-password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className={inputClass} />
          <p className="mt-1 text-xs text-slate-500">Use at least 10 characters with uppercase, lowercase, and a number.</p>
        </div>
        <Button type="submit" variant="secondary" disabled={saving}>
          {saving && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
          Update password
        </Button>
      </form>
    </main>
  );
}
