import React, { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Bell,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  MessageSquare,
  PlusCircle,
  ScanSearch,
  ShieldCheck,
  User,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../api/client";
import { CivicLogo, Button } from "../ui/Primitives";

interface NavItem {
  to: string;
  label: string;
  shortLabel: string;
  icon: React.ReactNode;
  adminOnly?: boolean;
}

export function AppShell({
  title,
  subtitle,
  actions,
  children,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    if (!user) return;
    api
      .listNotifications(true)
      .then((items) => {
        if (active) setUnreadCount(items.length);
      })
      .catch(() => {
        // Ignore silent badge failure
      });
    return () => {
      active = false;
    };
  }, [user]);

  const isAdmin = user?.role === "admin";

  const navItems: NavItem[] = isAdmin
    ? [
        {
          to: "/admin",
          label: "Operations",
          shortLabel: "Ops",
          icon: <ShieldCheck className="w-[18px] h-[18px]" />,
          adminOnly: true,
        },
        {
          to: "/complaints",
          label: "Complaint Queue",
          shortLabel: "Queue",
          icon: <ClipboardList className="w-[18px] h-[18px]" />,
        },
        {
          to: "/map",
          label: "City Map",
          shortLabel: "Map",
          icon: <MapPin className="w-[18px] h-[18px]" />,
        },
        {
          to: "/assistant",
          label: "AI Assistant",
          shortLabel: "Assistant",
          icon: <MessageSquare className="w-[18px] h-[18px]" />,
        },
        {
          to: "/ai-inspector",
          label: "AI Inspection",
          shortLabel: "AI Scan",
          icon: <ScanSearch className="w-[18px] h-[18px]" />,
        },
        {
          to: "/report",
          label: "Log Field Issue",
          shortLabel: "Report",
          icon: <PlusCircle className="w-[18px] h-[18px]" />,
        },
      ]
    : [
        {
          to: "/dashboard",
          label: "Citizen Portal",
          shortLabel: "Home",
          icon: <LayoutDashboard className="w-[18px] h-[18px]" />,
        },
        {
          to: "/report",
          label: "Report Issue",
          shortLabel: "Report",
          icon: <PlusCircle className="w-[18px] h-[18px]" />,
        },
        {
          to: "/complaints",
          label: "My & Public Feed",
          shortLabel: "Issues",
          icon: <ClipboardList className="w-[18px] h-[18px]" />,
        },
        {
          to: "/map",
          label: "City Map",
          shortLabel: "Map",
          icon: <MapPin className="w-[18px] h-[18px]" />,
        },
        {
          to: "/assistant",
          label: "AI Assistant",
          shortLabel: "Assistant",
          icon: <MessageSquare className="w-[18px] h-[18px]" />,
        },
        {
          to: "/ai-inspector",
          label: "AI Preview",
          shortLabel: "AI Scan",
          icon: <ScanSearch className="w-[18px] h-[18px]" />,
        },
      ];

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <div className="min-h-screen bg-[#F6F5F0] text-[#202A27] flex flex-col lg:flex-row">
      {/* Desktop Left Navigation Rail */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:shrink-0 bg-[#FFFFFF] border-r border-[#E5E5DF] lg:sticky lg:top-0 lg:h-screen">
        <div className="px-5 py-4 border-b border-[#E5E5DF]">
          <Link to="/" className="block focus:outline-none">
            <CivicLogo />
          </Link>
        </div>

        <nav aria-label="Primary Navigation" className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium min-h-[44px] transition-colors ${
                  isActive
                    ? "bg-[#53665A] text-white"
                    : "text-[#202A27] hover:bg-[#F6F5F0]"
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}

          {isAdmin && (
            <NavLink
              to="/dashboard"
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium min-h-[44px] transition-colors ${
                  isActive ? "bg-[#53665A] text-white" : "text-[#727873] hover:bg-[#F6F5F0]"
                }`
              }
            >
              <LayoutDashboard className="w-[18px] h-[18px]" />
              <span>Citizen View</span>
            </NavLink>
          )}
        </nav>

        <div className="p-4 border-t border-[#E5E5DF] space-y-3">
          <Link
            to="/dashboard#notifications"
            className="flex items-center justify-between px-3 py-2 rounded-md bg-[#F6F5F0] border border-[#E5E5DF] text-xs font-medium text-[#202A27] hover:bg-[#EFECE4]"
          >
            <span className="inline-flex items-center gap-2">
              <Bell className="w-4 h-4 text-[#53665A]" />
              Alerts
            </span>
            <span className="tabular-nums font-semibold px-1.5 py-0.5 rounded bg-[#FFFFFF] border border-[#E5E5DF]">
              {unreadCount}
            </span>
          </Link>

          <div className="flex items-center justify-between gap-2">
            <Link to="/profile" className="min-w-0 flex-1 hover:opacity-80">
              <p className="text-xs font-semibold text-[#202A27] truncate">{user?.full_name}</p>
              <p className="text-[11px] text-[#727873] capitalize truncate">
                {user?.role} · Profile settings
              </p>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              aria-label="Sign out"
              className="p-2 min-w-[40px] min-h-[40px] rounded-md border border-[#E5E5DF] text-[#727873] hover:text-[#B94B43] hover:bg-[#F7ECEB] inline-flex items-center justify-center"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile & Tablet Header */}
      <header className="lg:hidden sticky top-0 z-30 bg-[#FFFFFF] border-b border-[#E5E5DF] px-4 py-2.5 flex items-center justify-between">
        <Link to="/" className="focus:outline-none">
          <CivicLogo />
        </Link>

        <div className="flex items-center gap-2">
          <Link
            to="/dashboard#notifications"
            aria-label="Notifications"
            className="relative min-w-[44px] min-h-[44px] rounded-md border border-[#E5E5DF] inline-flex items-center justify-center text-[#202A27] hover:bg-[#F6F5F0]"
          >
            <Bell className="w-4 h-4" />
            {unreadCount > 0 && (
              <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-[#D9A441]" />
            )}
          </Link>
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            aria-label="Open navigation menu"
            className="min-w-[44px] min-h-[44px] rounded-md border border-[#E5E5DF] inline-flex items-center justify-center text-[#202A27] hover:bg-[#F6F5F0]"
          >
            <Menu className="w-5 h-5" />
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-[#202A27]/40"
            onClick={() => setDrawerOpen(false)}
            aria-hidden="true"
          />
          <div className="relative bg-[#FFFFFF] w-72 max-w-[85vw] h-full border-r border-[#E5E5DF] p-4 flex flex-col z-10">
            <div className="flex items-center justify-between pb-3 border-b border-[#E5E5DF]">
              <CivicLogo />
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                aria-label="Close menu"
                className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded-md text-[#727873] hover:text-[#202A27]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="py-4 flex-1 space-y-1 overflow-y-auto">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setDrawerOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-3 rounded-md text-sm font-medium min-h-[44px] ${
                      isActive ? "bg-[#53665A] text-white" : "text-[#202A27] hover:bg-[#F6F5F0]"
                    }`
                  }
                >
                  {item.icon}
                  <span>{item.label}</span>
                </NavLink>
              ))}
              {isAdmin && (
                <NavLink
                  to="/dashboard"
                  onClick={() => setDrawerOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-3 rounded-md text-sm font-medium min-h-[44px] ${
                      isActive ? "bg-[#53665A] text-white" : "text-[#727873] hover:bg-[#F6F5F0]"
                    }`
                  }
                >
                  <LayoutDashboard className="w-[18px] h-[18px]" />
                  <span>Citizen View</span>
                </NavLink>
              )}
              <NavLink
                to="/profile"
                onClick={() => setDrawerOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-3 rounded-md text-sm font-medium min-h-[44px] ${
                    isActive ? "bg-[#53665A] text-white" : "text-[#202A27] hover:bg-[#F6F5F0]"
                  }`
                }
              >
                <User className="w-[18px] h-[18px]" />
                <span>Profile Settings</span>
              </NavLink>
            </div>
            <div className="pt-3 border-t border-[#E5E5DF] space-y-3">
              <div>
                <p className="text-sm font-semibold text-[#202A27]">{user?.full_name}</p>
                <p className="text-xs text-[#727873] capitalize">
                  {user?.role} · {user?.email}
                </p>
              </div>
              <Button variant="secondary" onClick={handleLogout} className="w-full">
                <LogOut className="w-4 h-4" />
                Sign out
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 min-w-0 pb-24 lg:pb-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-7">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-5 border-b border-[#E5E5DF] mb-6">
            <div className="min-w-0">
              <h1 className="font-display font-bold text-xl sm:text-2xl text-[#202A27] leading-snug break-words">
                {title}
              </h1>
              {subtitle && <p className="text-sm text-[#727873] mt-0.5">{subtitle}</p>}
            </div>
            {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
          </div>
          {children}
        </div>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile Navigation"
        className="lg:hidden fixed bottom-0 left-0 right-0 z-30 bg-[#FFFFFF] border-t border-[#E5E5DF] safe-pb"
      >
        <div className="grid grid-cols-5">
          {navItems.slice(0, 5).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-2 min-h-[56px] text-[11px] font-medium transition-colors ${
                  isActive ? "text-[#53665A]" : "text-[#727873] hover:text-[#202A27]"
                }`
              }
            >
              {item.icon}
              <span className="mt-1 truncate max-w-full px-1">{item.shortLabel}</span>
            </NavLink>
          ))}
        </div>
      </nav>
    </div>
  );
}
