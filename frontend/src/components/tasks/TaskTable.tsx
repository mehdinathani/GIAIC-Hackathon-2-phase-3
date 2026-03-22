"use client";

import { Check, Trash2, Clock, RotateCcw } from "lucide-react";
import type { Task, Priority } from "@/types";

interface TaskTableProps {
  tasks: Task[];
  onToggle: (id: number) => void;
  onDelete: (id: number) => void;
  selectedIds?: Set<number>;
  onSelectChange?: (id: number, selected: boolean) => void;
  onSelectAll?: (selected: boolean) => void;
}

const priorityColors: Record<Priority, string> = {
  HIGH: "text-red-600",
  MEDIUM: "text-yellow-600",
  LOW: "text-green-600",
};

export function TaskTable({
  tasks,
  onToggle,
  onDelete,
  selectedIds,
  onSelectChange,
  onSelectAll,
}: TaskTableProps) {
  const allSelected = tasks.length > 0 && tasks.every((t) => selectedIds?.has(t.id));
  const someSelected = tasks.some((t) => selectedIds?.has(t.id));

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            {onSelectChange && (
              <th className="w-12 px-4 py-3">
                <input
                  type="checkbox"
                  checked={allSelected}
                  ref={(el) => {
                    if (el) el.indeterminate = someSelected && !allSelected;
                  }}
                  onChange={(e) => onSelectAll?.(e.target.checked)}
                  className="h-4 w-4 rounded border-gray-300"
                />
              </th>
            )}
            <th className="w-12 px-4 py-3"></th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Task
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Priority
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Due Date
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
              Tags
            </th>
            <th className="w-12 px-4 py-3"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200 bg-white">
          {tasks.map((task) => (
            <tr
              key={task.id}
              className={`${task.completed ? "bg-gray-50 opacity-60" : ""} ${
                task.is_overdue && !task.completed ? "bg-red-50" : ""
              }`}
            >
              {onSelectChange && (
                <td className="px-4 py-3">
                  <input
                    type="checkbox"
                    checked={selectedIds?.has(task.id) ?? false}
                    onChange={(e) => onSelectChange(task.id, e.target.checked)}
                    className="h-4 w-4 rounded border-gray-300"
                  />
                </td>
              )}
              <td className="px-4 py-3">
                <button
                  onClick={() => onToggle(task.id)}
                  className={`flex h-6 w-6 items-center justify-center rounded-full border-2 transition-colors ${
                    task.completed
                      ? "border-green-500 bg-green-500 text-white"
                      : "border-gray-300 hover:border-green-400"
                  }`}
                >
                  {task.completed && <Check className="h-4 w-4" />}
                </button>
              </td>
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  <span
                    className={`font-medium ${
                      task.completed ? "line-through text-gray-400" : "text-gray-900"
                    } ${task.is_overdue && !task.completed ? "text-red-700 font-bold" : ""}`}
                  >
                    {task.title}
                  </span>
                  {task.recurrence !== "NONE" && (
                    <RotateCcw className="h-4 w-4 text-gray-400" />
                  )}
                  {task.is_overdue && !task.completed && (
                    <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-bold text-red-700">
                      OVERDUE
                    </span>
                  )}
                </div>
                {task.description && (
                  <p className="text-sm text-gray-500 truncate max-w-md">
                    {task.description}
                  </p>
                )}
              </td>
              <td className="px-4 py-3">
                <span
                  className={`font-medium ${priorityColors[task.priority]}`}
                >
                  {task.priority}
                </span>
              </td>
              <td className="px-4 py-3">
                {task.due_date ? (
                  <span
                    className={`flex items-center gap-1 ${
                      task.is_overdue && !task.completed
                        ? "font-bold text-red-600"
                        : "text-gray-500"
                    }`}
                  >
                    <Clock className="h-4 w-4" />
                    {new Date(task.due_date).toLocaleDateString()}
                  </span>
                ) : (
                  <span className="text-gray-400">-</span>
                )}
              </td>
              <td className="px-4 py-3">
                <div className="flex flex-wrap gap-1">
                  {task.tags.map((tag) => (
                    <span
                      key={tag}
                      className="inline-block rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-700"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </td>
              <td className="px-4 py-3">
                <button
                  onClick={() => onDelete(task.id)}
                  className="text-gray-400 hover:text-red-500 transition-colors"
                  title="Delete task"
                >
                  <Trash2 className="h-5 w-5" />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {tasks.length === 0 && (
        <div className="py-12 text-center text-gray-500">
          No tasks found. Create your first task!
        </div>
      )}
    </div>
  );
}
