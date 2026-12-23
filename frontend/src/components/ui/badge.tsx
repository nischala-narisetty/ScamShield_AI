import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium transition-colors",
  {
    variants: {
      variant: {
        default: "border-cyan-500/30 bg-cyan-500/10 text-cyan-600 dark:text-cyan-300",
        secondary: "border-border bg-secondary text-secondary-foreground",
        danger: "border-red-500/35 bg-red-500/10 text-red-600 dark:text-red-400",
        warning: "border-amber-500/35 bg-amber-500/10 text-amber-700 dark:text-amber-300",
        safe: "border-emerald-500/35 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
        violet: "border-violet-500/35 bg-violet-500/10 text-violet-700 dark:text-violet-300",
        outline: "border-border text-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}
