import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

/**
 * Card variants for consistent styling across the application
 *
 * - default: Standard card with subtle hover effect
 * - interactive: Cards that are clickable/hoverable with green glow effect
 * - elevated: Cards with more prominent shadow and glow
 * - ghost: Minimal styling, transparent background
 */
const cardVariants = cva(
  "bg-card text-card-foreground flex flex-col gap-6 rounded-xl border py-6 transition-all duration-300",
  {
    variants: {
      variant: {
        default: [
          "shadow-sm",
          "hover:border-primary/30",
          "hover:shadow-md",
          "dark:hover:shadow-[0_8px_30px_rgba(0,0,0,0.3),0_0_20px_rgba(29,185,84,0.1)]",
        ],
        interactive: [
          "shadow-sm cursor-pointer",
          "hover:border-primary/50",
          "hover:-translate-y-0.5",
          "hover:shadow-lg",
          "dark:hover:shadow-[0_20px_40px_rgba(0,0,0,0.4),0_0_40px_rgba(29,185,84,0.15)]",
        ],
        elevated: [
          "shadow-md",
          "border-2",
          "dark:border-[rgba(29,185,84,0.5)]",
          "hover:dark:border-[rgba(29,185,84,0.7)]",
          "hover:-translate-y-1",
          "hover:shadow-xl",
          "dark:shadow-[0_8px_30px_rgba(0,0,0,0.3),0_0_20px_rgba(29,185,84,0.15)]",
          "dark:hover:shadow-[0_20px_50px_rgba(0,0,0,0.5),0_0_60px_rgba(29,185,84,0.3)]",
        ],
        ghost: [
          "bg-transparent border-transparent shadow-none",
          "hover:bg-accent/50",
          "hover:border-border/50",
        ],
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

export interface CardProps
  extends React.ComponentProps<"div">,
    VariantProps<typeof cardVariants> {}

function Card({ className, variant, ...props }: CardProps) {
  return (
    <div
      data-slot="card"
      className={cn(cardVariants({ variant }), className)}
      {...props}
    />
  )
}

function CardHeader({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-header"
      className={cn(
        "@container/card-header grid auto-rows-min grid-rows-[auto_auto] items-start gap-2 px-6 has-data-[slot=card-action]:grid-cols-[1fr_auto] [.border-b]:pb-6",
        className
      )}
      {...props}
    />
  )
}

function CardTitle({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-title"
      className={cn("leading-none font-semibold", className)}
      {...props}
    />
  )
}

function CardDescription({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-description"
      className={cn("text-muted-foreground text-sm", className)}
      {...props}
    />
  )
}

function CardAction({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-action"
      className={cn(
        "col-start-2 row-span-2 row-start-1 self-start justify-self-end",
        className
      )}
      {...props}
    />
  )
}

function CardContent({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-content"
      className={cn("px-6", className)}
      {...props}
    />
  )
}

function CardFooter({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-footer"
      className={cn("flex items-center px-6 [.border-t]:pt-6", className)}
      {...props}
    />
  )
}

export {
  Card,
  CardHeader,
  CardFooter,
  CardTitle,
  CardAction,
  CardDescription,
  CardContent,
  cardVariants,
}
