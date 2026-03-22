"use client";

import { Check, Trash2, Clock, RotateCcw } from "lucide-react";
import type { Task, Priority } from "@/types";

interface TaskCardProps {
  task: Task;
  onToggle: (id: number) => void;
  onDelete: (id: number) => void;
  onSelect?: (id: number, selected: boolean) => void;
  selected?: boolean;
}

const priorityColors: Record<Priority, string> = {
  HIGH: "border-l-red-500 bg-red-50",
  MEDIUM: "border-l-yellow-500 bg-yellow-50",
  LOW: "border-l-green-500 bg-green-50",
};

const priorityBadgeColors: Record<Priority, string> = {
  HIGH: "bg-red-100 text-red-800",
  MEDIUM: "bg-yellow-100 text-yellow-800",
  LOW: "bg-green-100 text-green-800",
};

export function TaskCard({
  task,
  onToggle,
  onDelete,
  onSelect,
  selected,
}: TaskCardProps) {
  const formattedDate = task.due_date
    ? new Date(task.due_date).toLocaleDateString()
    : null;

  return (
    <div
      className={`rounded-lg border-l-4 p-4 shadow-sm transition-all hover:shadow-md ${
        priorityColors[task.priority]
      } ${task.is_overdue && !task.completed ? "ring-2 ring-red-500" : ""} ${
        task.completed ? "opacity-60" : ""
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Checkbox for selection */}
        {onSelect && (
          <input
            type="checkbox"
            checked={selected}
            onChange={(e) => onSelect(task.id, e.target.checked)}
            className="mt-1 h-4 w-4 rounded border-gray-300"
          />
        )}

        {/* Complete button */}
        <button
          onClick={() => onToggle(task.id)}
          className={`mt-0.5 flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full border-2 transition-colors ${
            task.completed
              ? "border-green-500 bg-green-500 text-white"
              : "border-gray-300 hover:border-green-400"
          }`}
        >
          {task.completed && <Check className="h-4 w-4" />}
        </button>

        {/* Task content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3
              className={`font-medium text-gray-900 ${
                task.completed ? "line-through" : ""
              } ${task.is_overdue && !task.completed ? "text-red-700 font-bold" : ""}`}
            >
              {task.title}
            </h3>

            {/* Priority badge */}
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                priorityBadgeColors[task.priority]
              }`}
            >
              {task.priority}
            </span>

            {/* Recurrence indicator */}
            {task.recurrence !== "NONE" && (
              <span className="inline-flex items-center gap-1 text-xs text-gray-500">
                <RotateCcw className="h-3 w-3" />
                {task.recurrence}
              </span>
            )}

            {/* Overdue indicator */}
            {task.is_overdue && !task.completed && (
              <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-xs font-bold text-red-700">
                OVERDUE
              </span>
            )}
          </div>

          {task.description && (
            <p className="mt-1 text-sm text-gray-600">{task.description}</p>
          )}

          <div className="mt-2 flex flex-wrap items-center gap-2">
            {/* Due date */}
            {formattedDate && (
              <span
                className={`inline-flex items-center gap-1 text-xs ${
                  task.is_overdue && !task.completed
                    ? "font-bold text-red-600"
                    : "text-gray-500"
                }`}
              >
                <Clock className="h-3 w-3" />
                {formattedDate}
              </span>
            )}

            {/* Tags */}
            {task.tags.map((tag) => (
              <span
                key={tag}
                className="inline-block rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-700"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>

        {/* Delete button */}
        <button
          onClick={() => onDelete(task.id)}
          className="text-gray-400 hover:text-red-500 transition-colors"
          title="Delete task"
        >
          <Trash2 className="h-5 w-5" />
        </button>
      </div>
    </div>
  );
}
