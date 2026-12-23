import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, Mail, ShieldCheck, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ApiError } from "../api/client";
import type { UserRole } from "../types/api";
import { Button, CivicLogo, SurfaceCard } from "../components/ui/Primitives";

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("citizen");
  const [inviteCode, setInviteCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user =
        mode === "login"
          ? await login(email.trim(), password)
          : await register({
              email: email.trim(),
              full_name: fullName.trim(),
              password,
              role,
              admin_invite_code: role === "admin" ? inviteCode.trim() : undefined,
            });

      pushToast({
        kind: "success",
        title: mode === "login" ? "Signed in" : "Account created",
        message: `Welcome, ${user.full_name}`,
      });
      navigate(user.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Authentication failed.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F5F0] flex flex-col justify-between px-4 py-8">
      <div className="max-w-md w-full mx-auto">
        <div className="mb-6 flex items-center justify-between">
          <Link to="/">
            <CivicLogo />
          </Link>
          <Link to="/" className="text-xs font-medium text-[#727873] hover:text-[#202A27]">
            ← Back to overview
          </Link>
        </div>

        <SurfaceCard className="p-6 sm:p-7">
          <h1 className="font-display font-bold text-xl text-[#202A27]">
            {mode === "login" ? "Sign in to CivicLens AI" : "Create a CivicLens account"}
          </h1>
          <p className="text-sm text-[#727873] mt-1">
            {mode === "login"
              ? "Access citizen reporting or municipal engineering operations."
              : "Register to submit geotagged civic reports and track status updates."}
          </p>

          {error && (
            <div
              role="alert"
              className="mt-4 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-3.5 py-2.5 text-xs font-medium"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {mode === "register" && (
              <div>
                <label htmlFor="fullName" className="block text-xs font-medium text-[#202A27] mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    id="fullName"
                    type="text"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Aarav Deshmukh"
                    className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                  />
                </div>
              </div>
            )}

            <div>
              <label htmlFor="email" className="block text-xs font-medium text-[#202A27] mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@municipality.gov.in"
                  className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-medium text-[#202A27] mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="password"
                  type="password"
                  required
                  minLength={mode === "register" ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={mode === "register" ? "Minimum 8 characters" : "Enter password"}
                  className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                />
              </div>
            </div>

            {mode === "register" && (
              <div className="space-y-3 pt-1">
                <span className="block text-xs font-medium text-[#202A27]">Account Role</span>
                <div className="grid grid-cols-2 gap-2">
                  {(["citizen", "admin"] as const).map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setRole(r)}
                      className={`min-h-[44px] px-3 rounded-md border text-xs font-medium capitalize transition-colors ${
                        role === r
                          ? "bg-[#53665A] text-white border-[#53665A]"
                          : "bg-[#F6F5F0] text-[#202A27] border-[#E5E5DF] hover:bg-[#EFECE4]"
                      }`}
                    >
                      {r === "citizen" ? "Resident / Citizen" : "Municipal Admin"}
                    </button>
                  ))}
                </div>

                {role === "admin" && (
                  <div>
                    <label
                      htmlFor="inviteCode"
                      className="block text-xs font-medium text-[#202A27] mb-1.5"
                    >
                      Municipal Admin Invite Code
                    </label>
                    <div className="relative">
                      <ShieldCheck className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        id="inviteCode"
                        type="password"
                        required
                        value={inviteCode}
                        onChange={(e) => setInviteCode(e.target.value)}
                        placeholder="Configured ADMIN_INVITE_CODE"
                        className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                      />
                    </div>
                  </div>
                )}
              </div>
            )}

            <Button type="submit" loading={submitting} className="w-full">
              {mode === "login" ? "Sign In" : "Create Account"}
            </Button>
          </form>

          <div className="mt-5 pt-4 border-t border-[#E5E5DF] text-center text-xs text-[#727873]">
            {mode === "login" ? (
              <>
                New resident?{" "}
                <Link to="/register" className="text-[#53665A] font-medium hover:underline">
                  Create a citizen account
                </Link>
              </>
            ) : (
              <>
                Already registered?{" "}
                <Link to="/login" className="text-[#53665A] font-medium hover:underline">
                  Sign in here
                </Link>
              </>
            )}
          </div>
        </SurfaceCard>
      </div>

      <p className="text-center text-xs text-[#727873] mt-6">
        JWT-authenticated session · FastAPI & MongoDB backend
      </p>
    </div>
  );
}
