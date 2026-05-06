"use client"

/**
 * Spotify-Inspired Date Range Picker
 *
 * Features:
 * - Shows previous month and current month (not future)
 * - Explicit "From" and "To" buttons for clear date selection
 * - Modern dark theme matching PodForger's Sonic Noir aesthetic
 * - Smooth animations and hover states
 */

import * as React from "react"
import { ChevronLeft, ChevronRight, Calendar as CalendarIcon } from "lucide-react"
import {
  format,
  startOfMonth,
  endOfMonth,
  eachDayOfInterval,
  isSameMonth,
  isSameDay,
  isAfter,
  isBefore,
  addMonths,
  subMonths,
  startOfWeek,
  endOfWeek,
  isWithinInterval,
  isToday
} from "date-fns"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"

export interface DateRange {
  from: Date | undefined
  to: Date | undefined
}

export type SelectingMode = "from" | "to"

interface DateRangePickerProps {
  value: DateRange | undefined
  onChange: (range: DateRange | undefined) => void
  onClose?: () => void
  maxDate?: Date
  className?: string
}

const WEEKDAYS = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]

export function DateRangePicker({
  value,
  onChange,
  onClose,
  maxDate = new Date(),
  className,
}: DateRangePickerProps) {
  // Start with current month on the RIGHT, previous month on the LEFT
  const [rightMonth, setRightMonth] = React.useState(startOfMonth(new Date()))
  const leftMonth = subMonths(rightMonth, 1)

  // Track which date the user is selecting
  const [selectingMode, setSelectingMode] = React.useState<SelectingMode>("from")

  // Handle navigation - can go back in time but not into the future
  const canGoForward = !isSameMonth(rightMonth, startOfMonth(maxDate))

  const goToPreviousMonth = () => {
    setRightMonth(prev => subMonths(prev, 1))
  }

  const goToNextMonth = () => {
    if (canGoForward) {
      setRightMonth(prev => addMonths(prev, 1))
    }
  }

  // Handle date click
  const handleDateClick = (date: Date) => {
    if (isAfter(date, maxDate)) return

    if (selectingMode === "from") {
      // Setting the FROM date
      if (value?.to && isAfter(date, value.to)) {
        // If clicked date is after TO, reset TO
        onChange({ from: date, to: undefined })
      } else {
        onChange({ from: date, to: value?.to })
      }
      setSelectingMode("to")
    } else {
      // Setting the TO date
      if (value?.from && isBefore(date, value.from)) {
        // If clicked date is before FROM, swap them
        onChange({ from: date, to: value.from })
      } else {
        onChange({ from: value?.from, to: date })
      }
      setSelectingMode("from")
    }
  }

  // Generate calendar days for a month
  const getCalendarDays = (month: Date) => {
    const start = startOfWeek(startOfMonth(month))
    const end = endOfWeek(endOfMonth(month))
    return eachDayOfInterval({ start, end })
  }

  // Check if a date is in the selected range
  const isInRange = (date: Date) => {
    if (!value?.from || !value?.to) return false
    return isWithinInterval(date, { start: value.from, end: value.to })
  }

  // Check if date is the start or end of range
  const isRangeStart = (date: Date) => value?.from && isSameDay(date, value.from)
  const isRangeEnd = (date: Date) => value?.to && isSameDay(date, value.to)

  // Render a single month calendar
  const renderMonth = (month: Date, isLeft: boolean) => {
    const days = getCalendarDays(month)
    const weeks: Date[][] = []
    for (let i = 0; i < days.length; i += 7) {
      weeks.push(days.slice(i, i + 7))
    }

    return (
      <div className={cn("flex-1", isLeft ? "pr-3 border-r border-white/10" : "pl-3")}>
        <div className="text-center mb-4">
          <span className="text-sm font-semibold text-white/90">
            {format(month, "MMMM yyyy")}
          </span>
        </div>

        {/* Weekday headers */}
        <div className="grid grid-cols-7 gap-0 mb-2">
          {WEEKDAYS.map(day => (
            <div
              key={day}
              className="text-center text-xs font-medium text-white/40 py-1"
            >
              {day}
            </div>
          ))}
        </div>

        {/* Calendar grid */}
        <div className="space-y-0.5">
          {weeks.map((week, weekIdx) => (
            <div key={weekIdx} className="grid grid-cols-7 gap-0">
              {week.map((day, dayIdx) => {
                const isCurrentMonth = isSameMonth(day, month)
                const isDisabled = isAfter(day, maxDate)
                const inRange = isInRange(day)
                const isStart = isRangeStart(day)
                const isEnd = isRangeEnd(day)
                const isTodayDate = isToday(day)

                return (
                  <button
                    key={dayIdx}
                    type="button"
                    disabled={isDisabled || !isCurrentMonth}
                    onClick={() => handleDateClick(day)}
                    className={cn(
                      "relative h-9 w-full text-sm font-medium transition-all duration-150",
                      "focus:outline-none focus:ring-2 focus:ring-primary/50 focus:ring-offset-0",
                      !isCurrentMonth && "text-transparent pointer-events-none",
                      isCurrentMonth && !isDisabled && "text-white/80 hover:text-white",
                      isCurrentMonth && isDisabled && "text-white/20 cursor-not-allowed",
                      isTodayDate && isCurrentMonth && !isStart && !isEnd && "text-primary font-bold",
                      // Range styling
                      inRange && !isStart && !isEnd && "bg-primary/20",
                      isStart && "bg-primary text-black font-bold rounded-l-md",
                      isEnd && "bg-primary text-black font-bold rounded-r-md",
                      isStart && isEnd && "rounded-md",
                      // Hover effect for non-selected days
                      isCurrentMonth && !isDisabled && !isStart && !isEnd && "hover:bg-white/10 rounded-md"
                    )}
                  >
                    <span className="relative z-10">{format(day, "d")}</span>
                  </button>
                )
              })}
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className={cn("bg-[#181818] rounded-xl shadow-2xl border border-white/10 overflow-hidden", className)}>
      {/* Header with From/To selection */}
      <div className="p-4 border-b border-white/10 bg-gradient-to-r from-[#1a1a1a] to-[#222]">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-white/90 tracking-wide">
            Select Date Range
          </h3>
          {onClose && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              className="h-7 px-2 text-xs text-white/60 hover:text-white hover:bg-white/10"
            >
              Done
            </Button>
          )}
        </div>

        {/* From/To Selector Buttons */}
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => setSelectingMode("from")}
            className={cn(
              "flex-1 flex items-center gap-2 p-3 rounded-lg transition-all duration-200",
              "border-2",
              selectingMode === "from"
                ? "border-primary bg-primary/10 shadow-lg shadow-primary/20"
                : "border-white/10 bg-white/5 hover:border-white/20 hover:bg-white/10"
            )}
          >
            <CalendarIcon className={cn(
              "w-4 h-4",
              selectingMode === "from" ? "text-primary" : "text-white/40"
            )} />
            <div className="text-left">
              <div className={cn(
                "text-[10px] uppercase tracking-wider font-medium",
                selectingMode === "from" ? "text-primary" : "text-white/40"
              )}>
                From
              </div>
              <div className={cn(
                "text-sm font-semibold mt-0.5",
                value?.from ? "text-white" : "text-white/40"
              )}>
                {value?.from ? format(value.from, "MMM d, yyyy") : "Select date"}
              </div>
            </div>
          </button>

          <div className="flex items-center text-white/30">
            <ChevronRight className="w-4 h-4" />
          </div>

          <button
            type="button"
            onClick={() => setSelectingMode("to")}
            className={cn(
              "flex-1 flex items-center gap-2 p-3 rounded-lg transition-all duration-200",
              "border-2",
              selectingMode === "to"
                ? "border-primary bg-primary/10 shadow-lg shadow-primary/20"
                : "border-white/10 bg-white/5 hover:border-white/20 hover:bg-white/10"
            )}
          >
            <CalendarIcon className={cn(
              "w-4 h-4",
              selectingMode === "to" ? "text-primary" : "text-white/40"
            )} />
            <div className="text-left">
              <div className={cn(
                "text-[10px] uppercase tracking-wider font-medium",
                selectingMode === "to" ? "text-primary" : "text-white/40"
              )}>
                To
              </div>
              <div className={cn(
                "text-sm font-semibold mt-0.5",
                value?.to ? "text-white" : "text-white/40"
              )}>
                {value?.to ? format(value.to, "MMM d, yyyy") : "Select date"}
              </div>
            </div>
          </button>
        </div>
      </div>

      {/* Calendar Navigation */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-white/5">
        <button
          type="button"
          onClick={goToPreviousMonth}
          className="p-1.5 rounded-full hover:bg-white/10 text-white/60 hover:text-white transition-colors"
          aria-label="Previous month"
        >
          <ChevronLeft className="w-5 h-5" />
        </button>

        <div className="text-xs text-white/40 font-medium">
          {format(leftMonth, "MMM")} - {format(rightMonth, "MMM yyyy")}
        </div>

        <button
          type="button"
          onClick={goToNextMonth}
          disabled={!canGoForward}
          className={cn(
            "p-1.5 rounded-full transition-colors",
            canGoForward
              ? "hover:bg-white/10 text-white/60 hover:text-white"
              : "text-white/20 cursor-not-allowed"
          )}
          aria-label="Next month"
        >
          <ChevronRight className="w-5 h-5" />
        </button>
      </div>

      {/* Two-Month Calendar View */}
      <div className="flex p-4">
        {renderMonth(leftMonth, true)}
        {renderMonth(rightMonth, false)}
      </div>

      {/* Quick Actions Footer */}
      <div className="flex items-center justify-between px-4 py-3 border-t border-white/10 bg-black/20">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              const today = new Date()
              const weekAgo = subMonths(today, 0)
              weekAgo.setDate(today.getDate() - 7)
              onChange({ from: weekAgo, to: today })
            }}
            className="px-3 py-1.5 text-xs font-medium text-white/60 hover:text-white bg-white/5 hover:bg-white/10 rounded-full transition-colors"
          >
            Last 7 days
          </button>
          <button
            type="button"
            onClick={() => {
              const today = new Date()
              const monthAgo = new Date(today)
              monthAgo.setDate(today.getDate() - 30)
              onChange({ from: monthAgo, to: today })
            }}
            className="px-3 py-1.5 text-xs font-medium text-white/60 hover:text-white bg-white/5 hover:bg-white/10 rounded-full transition-colors"
          >
            Last 30 days
          </button>
        </div>

        <button
          type="button"
          onClick={() => onChange(undefined)}
          className="px-3 py-1.5 text-xs font-medium text-white/40 hover:text-white/60 transition-colors"
        >
          Clear
        </button>
      </div>
    </div>
  )
}
