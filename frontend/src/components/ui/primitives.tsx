import * as React from "react";
import { cn } from "@/lib/utils";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => {
    const variants = {
      primary:
        "bg-accent-primary text-white hover:bg-accent-primary/90 shadow-sm shadow-accent-primary/20",
      secondary:
        "bg-accent-secondary text-slate-950 hover:bg-accent-secondary/90 font-semibold",
      outline:
        "border border-border-subtle bg-transparent text-text-main hover:bg-bg-elevated",
      ghost: "bg-transparent text-text-muted hover:text-text-main hover:bg-bg-elevated/60",
      danger: "bg-accent-danger text-white hover:bg-accent-danger/90",
    };
    const sizes = {
      sm: "h-8 px-3 text-xs rounded-lg",
      md: "h-10 px-4 text-sm rounded-xl",
      lg: "h-12 px-6 text-base rounded-xl",
    };
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center gap-2 font-medium transition-all focus:outline-none focus:ring-2 focus:ring-accent-primary/50 disabled:opacity-50 disabled:pointer-events-none",
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export function Card({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-border-subtle bg-bg-card p-5 shadow-sm shadow-black/5 transition-colors",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function Badge({
  className,
  variant = "neutral",
  children,
}: {
  className?: string;
  variant?: "neutral" | "primary" | "secondary" | "success" | "warning" | "danger";
  children: React.ReactNode;
}) {
  const styles = {
    neutral: "bg-bg-elevated text-text-muted border-border-subtle",
    primary: "bg-accent-primary/15 text-accent-primary border-accent-primary/30",
    secondary: "bg-accent-secondary/15 text-accent-secondary border-accent-secondary/30",
    success: "bg-accent-success/15 text-accent-success border-accent-success/30",
    warning: "bg-accent-warning/15 text-accent-warning border-accent-warning/30",
    danger: "bg-accent-danger/15 text-accent-danger border-accent-danger/30",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function Input({
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm text-text-main placeholder:text-text-muted/60 focus:border-accent-primary focus:outline-none focus:ring-2 focus:ring-accent-primary/25",
        className
      )}
      {...props}
    />
  );
}

export function Textarea({
  className,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm text-text-main placeholder:text-text-muted/60 focus:border-accent-primary focus:outline-none focus:ring-2 focus:ring-accent-primary/25",
        className
      )}
      {...props}
    />
  );
}

export function ProgressBar({ value, className }: { value: number; className?: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("h-2 w-full overflow-hidden rounded-full bg-bg-secondary", className)}>
      <div
        className="h-full rounded-full bg-gradient-to-r from-accent-primary to-accent-secondary transition-all duration-500"
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn("animate-pulse rounded-xl bg-bg-elevated/70", className)} />
  );
}

export function statusBadgeVariant(
  status: string
): "neutral" | "primary" | "secondary" | "success" | "warning" | "danger" {
  switch (status) {
    case "COMPLETED":
    case "APPROVED":
      return "success";
    case "RUNNING":
    case "IN_PROGRESS":
    case "EXECUTION":
    case "RESEARCH":
    case "PLANNING":
    case "DELEGATION":
    case "VERIFICATION":
    case "UNDERSTANDING":
      return "secondary";
    case "WAITING_FOR_APPROVAL":
    case "WAITING_APPROVAL":
    case "PAUSED":
    case "REPLANNING":
    case "PENDING":
      return "warning";
    case "FAILED":
    case "REJECTED":
    case "CANCELLED":
      return "danger";
    default:
      return "neutral";
  }
}

