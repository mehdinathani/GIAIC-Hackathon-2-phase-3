"use client";

import { useState, useCallback } from "react";
import { Plus, Grid, List, Loader2, Trash2, Check } from "lucide-react";
import { useTasks } from "@/hooks/useTasks";
import { TaskCard } from "@/components/tasks/TaskCard";
import { TaskTable } from "@/components/tasks/TaskTable";
import { TaskForm } from "@/components/tasks/TaskForm";
import { SearchBar } from "@/components/tasks/SearchBar";
import { PriorityFilter } from "@/components/tasks/PriorityFilter";
import type { TaskCreateInput, Priority } from "@/types";

type ViewMode = "grid" | "table";

export default function TasksPage() {
  const {
    tasks,
    total,
    loading,
    error,
    filters,
    setFilters,
    addTask,
    removeTask,
    toggleTaskComplete,
    completeTaskWithRecurrence,
  } = useTasks();

  const [viewMode, setViewMode] = useState<ViewMode>("grid");
  const [showForm, setShowForm] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [notification, setNotification] = useState<{
    message: string;
    type: "success" | "error" | "info";
  } | null>(null);
  const [isBulkOperating, setIsBulkOperating] = useState(false);

  // Show notification
  const showNotification = useCallback(
    (message: string, type: "success" | "error" | "info" = "success") => {
      setNotification({ message, type });
      setTimeout(() => setNotification(null), 5000);
    },
    []
  );

  // Handle search change
  const handleSearchChange = useCallback(
    (search: string) => {
      setFilters({ ...filters, search: search || undefined });
    },
    [filters, setFilters]
  );

  // Handle priority filter change
  const handlePriorityChange = useCallback(
    (priority: Priority | undefined) => {
      setFilters({ ...filters, priority });
    },
    [filters, setFilters]
  );

  async function handleCreateTask(data: TaskCreateInput) {
    setIsCreating(true);
    const task = await addTask(data);
    setIsCreating(false);

    if (task) {
      setShowForm(false);
      showNotification("Task created successfully!");
    }
  }

  async function handleToggle(id: number) {
    const task = tasks.find((t) => t.id === id);
    if (!task) return;

    // Use completeTaskWithRecurrence if task has recurrence and is not completed
    if (task.recurrence !== "NONE" && !task.completed) {
      const result = await completeTaskWithRecurrence(id);
      if (result?.new_task) {
        showNotification(
          `Task completed! New ${task.recurrence.toLowerCase()} task created.`,
          "success"
        );
      }
    } else {
      await toggleTaskComplete(id);
    }
  }

  async function handleDelete(id: number) {
    if (confirm("Are you sure you want to delete this task?")) {
      const success = await removeTask(id);
      if (success) {
        setSelectedIds((prev) => {
          const newSet = new Set(prev);
          newSet.delete(id);
          return newSet;
        });
        showNotification("Task deleted");
      }
    }
  }

  function handleSelectChange(id: number, selected: boolean) {
    setSelectedIds((prev) => {
      const newSet = new Set(prev);
      if (selected) {
        newSet.add(id);
      } else {
        newSet.delete(id);
      }
      return newSet;
    });
  }

  function handleSelectAll(selected: boolean) {
    if (selected) {
      setSelectedIds(new Set(tasks.map((t) => t.id)));
    } else {
      setSelectedIds(new Set());
    }
  }

  // Bulk delete
  async function handleBulkDelete() {
    if (selectedIds.size === 0) return;

    if (
      !confirm(
        `Are you sure you want to delete ${selectedIds.size} task(s)?`
      )
    ) {
      return;
    }

    setIsBulkOperating(true);
    const promises = Array.from(selectedIds).map((id) => removeTask(id));
    const results = await Promise.all(promises);
    setIsBulkOperating(false);

    const successCount = results.filter(Boolean).length;
    setSelectedIds(new Set());
    showNotification(`Deleted ${successCount} task(s)`);
  }

  // Bulk complete
  async function handleBulkComplete() {
    if (selectedIds.size === 0) return;

    setIsBulkOperating(true);
    const promises = Array.from(selectedIds).map(async (id) => {
      const task = tasks.find((t) => t.id === id);
      if (task && !task.completed) {
        if (task.recurrence !== "NONE") {
          await completeTaskWithRecurrence(id);
        } else {
          await toggleTaskComplete(id);
        }
        return true;
      }
      return false;
    });

    const results = await Promise.all(promises);
    setIsBulkOperating(false);

    const successCount = results.filter(Boolean).length;
    setSelectedIds(new Set());
    showNotification(`Completed ${successCount} task(s)`);
  }

  const pendingTasks = tasks.filter((t) => !t.completed);
  const completedTasks = tasks.filter((t) => t.completed);
  const hasSelectedTasks = selectedIds.size > 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Tasks</h1>
          <p className="text-sm text-gray-500">
            {total} total • {pendingTasks.length} pending
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* View Toggle */}
          <div className="flex rounded-md border border-gray-300">
            <button
              onClick={() => setViewMode("grid")}
              className={`p-2 ${
                viewMode === "grid"
                  ? "bg-gray-100 text-gray-900"
                  : "text-gray-500 hover:text-gray-700"
              }`}
              title="Grid view"
            >
              <Grid className="h-5 w-5" />
            </button>
            <button
              onClick={() => setViewMode("table")}
              className={`p-2 ${
                viewMode === "table"
                  ? "bg-gray-100 text-gray-900"
                  : "text-gray-500 hover:text-gray-700"
              }`}
              title="Table view"
            >
              <List className="h-5 w-5" />
            </button>
          </div>

          {/* Add Task Button */}
          <button
            onClick={() => setShowForm(true)}
            className="flex items-center gap-2 rounded-md bg-blue-600 px-4 py-2 text-white hover:bg-blue-700"
          >
            <Plus className="h-5 w-5" />
            Add Task
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:max-w-md">
          <SearchBar
            value={filters.search || ""}
            onChange={handleSearchChange}
            placeholder="Search tasks..."
          />
        </div>
        <PriorityFilter
          value={filters.priority}
          onChange={handlePriorityChange}
        />
      </div>

      {/* Bulk Actions */}
      {hasSelectedTasks && (
        <div className="flex items-center gap-4 rounded-md bg-blue-50 p-4">
          <span className="text-sm font-medium text-blue-800">
            {selectedIds.size} task(s) selected
          </span>
          <div className="flex gap-2">
            <button
              onClick={handleBulkComplete}
              disabled={isBulkOperating}
              className="flex items-center gap-1 rounded-md bg-green-600 px-3 py-1.5 text-sm text-white hover:bg-green-700 disabled:opacity-50"
            >
              <Check className="h-4 w-4" />
              Complete
            </button>
            <button
              onClick={handleBulkDelete}
              disabled={isBulkOperating}
              className="flex items-center gap-1 rounded-md bg-red-600 px-3 py-1.5 text-sm text-white hover:bg-red-700 disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4" />
              Delete
            </button>
            <button
              onClick={() => setSelectedIds(new Set())}
              className="rounded-md px-3 py-1.5 text-sm text-gray-600 hover:bg-blue-100"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Notification */}
      {notification && (
        <div
          className={`rounded-md p-4 ${
            notification.type === "success"
              ? "bg-green-50 text-green-800"
              : notification.type === "error"
              ? "bg-red-50 text-red-800"
              : "bg-blue-50 text-blue-800"
          }`}
        >
          {notification.message}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-md bg-red-50 p-4 text-red-800">{error}</div>
      )}

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
        </div>
      )}

      {/* Task List */}
      {!loading && (
        <>
          {viewMode === "grid" ? (
            <div className="space-y-4">
              {/* Pending Tasks */}
              {pendingTasks.length > 0 && (
                <div className="space-y-3">
                  {pendingTasks.map((task) => (
                    <TaskCard
                      key={task.id}
                      task={task}
                      onToggle={handleToggle}
                      onDelete={handleDelete}
                      selected={selectedIds.has(task.id)}
                      onSelect={handleSelectChange}
                    />
                  ))}
                </div>
              )}

              {/* Completed Tasks */}
              {completedTasks.length > 0 && (
                <div className="mt-8">
                  <h2 className="mb-3 text-lg font-medium text-gray-700">
                    Completed ({completedTasks.length})
                  </h2>
                  <div className="space-y-3">
                    {completedTasks.map((task) => (
                      <TaskCard
                        key={task.id}
                        task={task}
                        onToggle={handleToggle}
                        onDelete={handleDelete}
                        selected={selectedIds.has(task.id)}
                        onSelect={handleSelectChange}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Empty State */}
              {tasks.length === 0 && (
                <div className="py-12 text-center">
                  <p className="text-gray-500">
                    {filters.search || filters.priority
                      ? "No tasks match your filters"
                      : "No tasks yet."}
                  </p>
                  {!filters.search && !filters.priority && (
                    <button
                      onClick={() => setShowForm(true)}
                      className="mt-4 text-blue-600 hover:text-blue-700"
                    >
                      Create your first task
                    </button>
                  )}
                </div>
              )}
            </div>
          ) : (
            <TaskTable
              tasks={tasks}
              onToggle={handleToggle}
              onDelete={handleDelete}
              selectedIds={selectedIds}
              onSelectChange={handleSelectChange}
              onSelectAll={handleSelectAll}
            />
          )}
        </>
      )}

      {/* Task Form Modal */}
      {showForm && (
        <TaskForm
          onSubmit={handleCreateTask}
          onCancel={() => setShowForm(false)}
          isLoading={isCreating}
        />
      )}
    </div>
  );
}
