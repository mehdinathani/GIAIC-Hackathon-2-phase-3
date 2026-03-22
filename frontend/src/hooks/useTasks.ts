"use client";

import { useState, useEffect, useCallback } from "react";
import {
  fetchTasks,
  createTask,
  deleteTask,
  toggleTask,
  completeTask,
} from "@/lib/api";
import type { Task, TaskCreateInput, TaskFilters, TaskListResponse } from "@/types";

interface UseTasksResult {
  tasks: Task[];
  total: number;
  page: number;
  perPage: number;
  loading: boolean;
  error: string | null;
  filters: TaskFilters;
  setFilters: (filters: TaskFilters) => void;
  refresh: () => Promise<void>;
  addTask: (data: TaskCreateInput) => Promise<Task | null>;
  removeTask: (id: number) => Promise<boolean>;
  toggleTaskComplete: (id: number) => Promise<Task | null>;
  completeTaskWithRecurrence: (id: number) => Promise<{
    completed_task: Task;
    new_task?: Task;
  } | null>;
}

export function useTasks(initialFilters: TaskFilters = {}): UseTasksResult {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(50);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFiltersState] = useState<TaskFilters>(initialFilters);
  const [hasLoaded, setHasLoaded] = useState(false);

  const loadTasks = useCallback(async () => {
    if (!hasLoaded) setLoading(true);
    setError(null);

    try {
      const response = await fetchTasks(filters);
      setTasks(response.tasks);
      setTotal(response.total);
      setPage(response.page);
      setPerPage(response.per_page);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to load tasks";
      setError(message);
      console.error("Failed to load tasks:", err);
    } finally {
      setLoading(false);
      setHasLoaded(true);
    }
  }, [filters, hasLoaded]);

  // Load tasks on mount and when filters change
  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const setFilters = useCallback((newFilters: TaskFilters) => {
    setFiltersState(newFilters);
  }, []);

  const refresh = useCallback(async () => {
    await loadTasks();
  }, [loadTasks]);

  const addTask = useCallback(async (data: TaskCreateInput): Promise<Task | null> => {
    setError(null);
    try {
      const task = await createTask(data);
      // Refresh to get updated list
      await loadTasks();
      return task;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to create task";
      setError(message);
      console.error("Failed to create task:", err);
      return null;
    }
  }, [loadTasks]);

  const removeTask = useCallback(async (id: number): Promise<boolean> => {
    setError(null);
    try {
      await deleteTask(id);
      // Update local state immediately
      setTasks((prev) => prev.filter((t) => t.id !== id));
      setTotal((prev) => prev - 1);
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to delete task";
      setError(message);
      console.error("Failed to delete task:", err);
      return false;
    }
  }, []);

  const toggleTaskComplete = useCallback(async (id: number): Promise<Task | null> => {
    setError(null);
    try {
      const task = await toggleTask(id);
      // Update local state immediately
      setTasks((prev) =>
        prev.map((t) => (t.id === id ? task : t))
      );
      return task;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to toggle task";
      setError(message);
      console.error("Failed to toggle task:", err);
      return null;
    }
  }, []);

  const completeTaskWithRecurrence = useCallback(
    async (id: number) => {
      setError(null);
      try {
        const result = await completeTask(id);
        // Refresh to get updated list (including new recurring task)
        await loadTasks();
        return result;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Failed to complete task";
        setError(message);
        console.error("Failed to complete task:", err);
        return null;
      }
    },
    [loadTasks]
  );

  return {
    tasks,
    total,
    page,
    perPage,
    loading,
    error,
    filters,
    setFilters,
    refresh,
    addTask,
    removeTask,
    toggleTaskComplete,
    completeTaskWithRecurrence,
  };
}
