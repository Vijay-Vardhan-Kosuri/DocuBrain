import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { api } from "../../api/client";
import { useAuthStore } from "../../store/authStore";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
  mfa_code: z.string().optional(),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  organization_name: z.string().optional(),
});

const DEMO_ACCOUNTS = [
  { label: "Super Admin", email: "superadmin@docubrain.local" },
  { label: "Org Admin", email: "admin@docubrain.local" },
  { label: "AI Analyst", email: "analyst@docubrain.local" },
  { label: "Standard User", email: "user@docubrain.local" },
  { label: "Viewer", email: "viewer@docubrain.local" },
  { label: "Auditor", email: "auditor@docubrain.local" },
];

export function LoginPage() {
  const navigate = useNavigate();
  const { setAuth, addToast } = useAuthStore();
  const [mfaRequired, setMfaRequired] = useState(false);
  const [error, setError] = useState("");
  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: z.infer<typeof loginSchema>) => {
    setError("");
    try {
      const res = await api.post("/auth/login/", values);
      setAuth(res.data.user, res.data.access, res.data.refresh);
      addToast("success", "Signed in successfully.");
      navigate("/dashboard");
    } catch (err: any) {
      const data = err.response?.data;
      if (data?.error?.details?.mfa_required || data?.mfa_required) {
        setMfaRequired(true);
      }
      setError(data?.error?.message || data?.detail || "Sign in failed.");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Sign in to DocuBrain</h1>
        <p className="mt-1 text-sm text-slate-500">AI Document Intelligence Platform</p>

        {error && (
          <div className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Email</label>
            <input
              type="email"
              {...register("email")}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
            />
            {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Password</label>
            <input
              type="password"
              {...register("password")}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
            />
            {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
          </div>

          {mfaRequired && (
            <div>
              <label className="block text-sm font-medium text-slate-700">MFA Verification Code</label>
              <input
                type="text"
                {...register("mfa_code")}
                placeholder="6-digit code"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-md bg-brand-600 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            {isSubmitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="mt-5 flex items-center justify-between text-sm">
          <Link to="/forgot-password" className="text-brand-600 hover:underline">
            Forgot password?
          </Link>
          <Link to="/register" className="text-brand-600 hover:underline">
            Create account
          </Link>
        </div>

        <div className="mt-6 border-t border-slate-200 pt-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Quick-Fill Demo Accounts
          </p>
          <div className="mt-2 grid grid-cols-2 gap-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => {
                  setValue("email", acc.email);
                  const envPass = import.meta.env.VITE_DEMO_PASSWORD || "";
                  if (envPass) setValue("password", envPass);
                }}
                className="rounded border border-slate-200 bg-slate-50 px-2 py-1 text-left text-xs font-medium text-slate-700 hover:border-brand-500 hover:bg-brand-50"
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [verifyToken, setVerifyToken] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: z.infer<typeof registerSchema>) => {
    setError("");
    try {
      const res = await api.post("/auth/register/", values);
      if (res.data.verification_token) {
        setVerifyToken(res.data.verification_token);
      } else {
        navigate("/login");
      }
    } catch (err: any) {
      setError(err.response?.data?.error?.message || "Registration failed.");
    }
  };

  const handleVerifyNow = async () => {
    try {
      await api.post("/auth/verify-email/", { token: verifyToken });
      navigate("/login");
    } catch {
      setError("Verification failed.");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Create your DocuBrain account</h1>
        {error && (
          <div className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
        {verifyToken ? (
          <div className="mt-6 space-y-4">
            <p className="text-sm text-slate-700">
              Account created. Verify your email address to activate login.
            </p>
            <button
              type="button"
              onClick={handleVerifyNow}
              className="w-full rounded-md bg-emerald-600 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              Verify Email & Continue to Login
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700">Full Name</label>
              <input
                type="text"
                {...register("full_name")}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Work Email</label>
              <input
                type="email"
                {...register("email")}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Password</label>
              <input
                type="password"
                {...register("password")}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Organization Name (optional)
              </label>
              <input
                type="text"
                {...register("organization_name")}
                placeholder="Acme Corp"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-md bg-brand-600 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {isSubmitting ? "Creating account..." : "Create account"}
            </button>
          </form>
        )}
        <p className="mt-5 text-center text-sm text-slate-600">
          Already have an account?{" "}
          <Link to="/login" className="text-brand-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const urlToken = searchParams.get("token");

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post("/auth/forgot-password/", { email });
    setSent(true);
    if (res.data.reset_token) setResetToken(res.data.reset_token);
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/auth/reset-password/", {
      token: urlToken || resetToken,
      new_password: newPassword,
    });
    navigate("/login");
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-xl font-bold text-slate-900">Reset Password</h1>
        {urlToken || resetToken ? (
          <form onSubmit={handleConfirmReset} className="mt-4 space-y-4">
            <label className="block text-sm font-medium text-slate-700">New Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-md bg-brand-600 py-2 text-sm font-semibold text-white"
            >
              Set New Password
            </button>
          </form>
        ) : sent ? (
          <p className="mt-4 text-sm text-slate-600">
            If an account exists for that email, reset instructions have been sent.
          </p>
        ) : (
          <form onSubmit={handleRequestReset} className="mt-4 space-y-4">
            <label className="block text-sm font-medium text-slate-700">Account Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-md bg-brand-600 py-2 text-sm font-semibold text-white"
            >
              Send Reset Link
            </button>
          </form>
        )}
        <div className="mt-4 text-sm">
          <Link to="/login" className="text-brand-600 hover:underline">
            Back to login
          </Link>
        </div>
      </div>
    </div>
  );
}
