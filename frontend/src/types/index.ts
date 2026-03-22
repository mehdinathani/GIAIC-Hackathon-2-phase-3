/**
 * TypeScript types for the Todo Evolution frontend.
 */

export type Priority = "HIGH" | "MEDIUM" | "LOW";
export type Recurrence = "NONE" | "DAILY" | "WEEKLY";

export interface Task {
  id: number;
  user_id: string;
  title: string;
  description: string | null;
  priority: Priority;
  completed: boolean;
  tags: string[];
  due_date: string | null;
  recurrence: Recurrence;
  created_at: string;
  updated_at: string;
  is_overdue: boolean;
}

export interface TaskCreateInput {
  title: string;
  description?: string;
  priority?: Priority;
  tags?: string[];
  due_date?: string;
  recurrence?: Recurrence;
}

export interface TaskUpdateInput {
  title?: string;
  description?: string;
  priority?: Priority;
  tags?: string[];
  due_date?: string;
  recurrence?: Recurrence;
  completed?: boolean;
}

export interface TaskFilters {
  priority?: Priority;
  completed?: boolean;
  tag?: string;
  search?: string;
  sort?: "priority" | "due" | "title" | "created";
  page?: number;
  per_page?: number;
}

export interface TaskListResponse {
  tasks: Task[];
  total: number;
  page: number;
  per_page: number;
}
