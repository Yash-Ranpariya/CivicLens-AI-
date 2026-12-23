import React, { useState } from "react";
import { LogOut, Mail, ShieldCheck, User } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDateTime } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import { Button, SurfaceCard } from "../components/ui/Primitives";

export function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (fullName.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await api.updateProfile({ full_name: fullName.trim() });
      await refreshUser();
      pushToast({ kind: "success", title: "Profile updated" });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleSignOut = () => {
    logout();
    navigate("/");
  };

  return (
    <AppShell
      title="Profile & Account Settings"
      subtitle="Manage your CivicLens identity, review access permissions, and check session protections."
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start max-w-4xl">
        <SurfaceCard className="lg:col-span-7 p-5 sm:p-6">
          <h2 className="font-display font-semibold text-base text-[#202A27] flex items-center gap-2">
            <User className="w-4 h-4 text-[#53665A]" />
            Account Information
          </h2>

          {error && (
            <div
              role="alert"
              className="mt-4 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-3.5 py-2.5 text-xs"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSave} className="mt-4 space-y-4">
            <div>
              <label htmlFor="profileEmail" className="block text-xs font-medium text-[#202A27] mb-1">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#727873] absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="profileEmail"
                  type="email"
                  disabled
                  value={user?.email || ""}
                  className="w-full min-h-[44px] pl-9 pr-3 text-sm bg-[#F6F5F0] text-[#727873] border border-[#E5E5DF] rounded-md cursor-not-allowed"
                />
              </div>
            </div>

            <div>
              <label htmlFor="profileName" className="block text-xs font-medium text-[#202A27] mb-1">
                Full Name
              </label>
              <input
                id="profileName"
                type="text"
                required
                minLength={2}
                maxLength={120}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
              />
            </div>

            <div className="flex flex-col sm:flex-row gap-2 pt-1">
              <Button type="submit" loading={saving} className="w-full sm:w-auto">
                Save Changes
              </Button>
              <Button
                type="button"
                variant="secondary"
                onClick={handleSignOut}
                className="w-full sm:w-auto"
              >
                <LogOut className="w-4 h-4" />
                Sign Out
              </Button>
            </div>
          </form>
        </SurfaceCard>

        <SurfaceCard className="lg:col-span-5 p-5 space-y-3 text-xs">
          <h2 className="font-display font-semibold text-sm text-[#202A27] flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#53665A]" />
            Role & Privacy Scope
          </h2>
          <div className="flex items-center justify-between py-1.5 border-b border-[#E5E5DF]">
            <span className="text-[#727873]">Assigned Role</span>
            <span className="font-semibold text-[#202A27] capitalize px-2 py-0.5 rounded bg-[#F6F5F0] border border-[#E5E5DF]">
              {user?.role}
            </span>
          </div>
          <div className="flex items-center justify-between py-1.5 border-b border-[#E5E5DF]">
            <span className="text-[#727873]">Account State</span>
            <span className="font-semibold text-[#477B5C]">
              {user?.is_active ? "Active" : "Disabled"}
            </span>
          </div>
          <div className="flex items-center justify-between py-1.5 border-b border-[#E5E5DF]">
            <span className="text-[#727873]">Registered</span>
            <span className="font-medium text-[#202A27] tabular-nums">
              {user?.created_at ? formatDateTime(user.created_at) : "—"}
            </span>
          </div>
          <p className="text-[#727873] leading-relaxed pt-1">
            {user?.role === "admin"
              ? "Admin permissions allow inspecting department queues, updating status timelines, and removing invalid reports."
              : "Citizen accounts are isolated: only you and authorized municipal administrators can inspect complaints and AI logs created by your account."}
          </p>
        </SurfaceCard>
      </div>
    </AppShell>
  );
}
