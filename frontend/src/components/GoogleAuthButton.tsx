import { LoaderCircle } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../lib/api";
import { getStudentLandingPath } from "../lib/assessments";
import { Button } from "./ui/button";

interface GoogleCredentialResponse {
  credential?: string;
}

interface GoogleIdClient {
  initialize: (config: {
    client_id: string;
    callback: (response: GoogleCredentialResponse) => void;
  }) => void;
  prompt: () => void;
}

function getGoogleIdClient(): GoogleIdClient | undefined {
  const win = window as unknown as Record<string, unknown>;
  const googleObj = win["google"] as { accounts?: { id?: GoogleIdClient } } | undefined;
  return googleObj?.accounts?.id;
}

interface GoogleAuthButtonProps {
  label?: string;
  rememberMe?: boolean;
  onError: (message: string) => void;
  onSuccessStart?: () => void;
}
export function GoogleAuthButton({
  label = "Continue with Google",
  rememberMe = false,
  onError,
  onSuccessStart,
}: GoogleAuthButtonProps) {
  const { loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const completed = useRef(false);
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim() ?? "";

  useEffect(() => {
    if (!clientId) return;
    if (document.getElementById("google-gsi-script")) return;
    const script = document.createElement("script");
    script.id = "google-gsi-script";
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    document.head.appendChild(script);
  }, [clientId]);

  async function handleCredential(credential: string) {
    if (completed.current) return;
    setBusy(true);
    onError("");
    try {
      onSuccessStart?.();
      const authUser = await loginWithGoogle(credential, rememberMe);
      completed.current = true;
      const target = authUser.role === "admin" ? "/admin" : await getStudentLandingPath();
      navigate(target, { replace: true });
    } catch (err) {
      completed.current = false;
      onError(
        err instanceof ApiError
          ? err.message
          : "We could not complete Google sign-in. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  function handleClick() {
    if (!clientId) {
      onError("Google Sign-In is not configured yet. Set VITE_GOOGLE_CLIENT_ID and GOOGLE_CLIENT_ID to enable it.");
      return;
    }
    const gsiId = getGoogleIdClient();
    if (!gsiId) {
      onError("Google Identity Services is still loading. Please try again in a moment.");
      return;
    }
    gsiId.initialize({
      client_id: clientId,
      callback: (response) => {
        if (response.credential) {
          void handleCredential(response.credential);
        } else {
          onError("Google sign-in was cancelled or did not return a credential.");
        }
      },
    });
    gsiId.prompt();
  }

  return (
    <Button
      type="button"
      variant="secondary"
      className="w-full border border-indigo-200 bg-white text-slate-800 hover:bg-indigo-50"
      onClick={handleClick}
      disabled={busy}
    >
      {busy && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
      <span>{busy ? "Connecting to Google…" : label}</span>
    </Button>
  );
}
