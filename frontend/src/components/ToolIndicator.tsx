/**
 * =============================================================================
 * ToolIndicator Component — Shows active tool activity during streaming
 * =============================================================================
 *
 * Displays visual indicators when the ReAct agent is using tools (STREAM-02).
 * Shows messages like "Searching the web…", "Fetching Google Trends…"
 * with an animated spinner.
 *
 * These indicators help the user understand what the AI is doing while
 * waiting for a response, improving the perceived responsiveness.
 *
 * Props:
 *   activities — Array of current tool activities from the chat store
 *
 * Usage:
 *   <ToolIndicator activities={toolActivities} />
 * =============================================================================
 */

import { Loader2 } from "lucide-react";
import type { ToolActivity } from "../types";

interface ToolIndicatorProps {
  /** Array of current tool activities (active and completed) */
  activities: ToolActivity[];
}

/**
 * Renders a list of tool activity indicators.
 *
 * Active tools show with a spinning loader.
 * Completed tools show with a checkmark.
 * Only renders when there are activities to display.
 */
export function ToolIndicator({ activities }: ToolIndicatorProps) {
  // Don't render anything if there are no activities
  if (activities.length === 0) return null;

  return (
    <div className="flex flex-col gap-1 px-4 py-2">
      {activities.map((activity) => (
        <div
          key={activity.tool}
          className={`
            flex items-center gap-2 text-sm rounded-lg px-3 py-1.5
            ${
              activity.isActive
                ? "text-primary-400 bg-primary-900/20"
                : "text-dark-400 bg-dark-800/50"
            }
            transition-colors duration-300
          `}
        >
          {/* Animated spinner for active tools, checkmark for completed */}
          {activity.isActive ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <svg
              className="w-3.5 h-3.5 text-green-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M5 13l4 4L19 7"
              />
            </svg>
          )}
          <span>{activity.message}</span>
        </div>
      ))}
    </div>
  );
}
