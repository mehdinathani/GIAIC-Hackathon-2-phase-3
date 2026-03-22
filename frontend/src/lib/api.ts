/**
 * API Client with JWT Authentication
 *
 * Handles communication with the backend API,
 * automatically attaching JWT tokens from Better Auth.
 */

// API requests go through Next.js rewrite proxy (same-origin, no CORS needed)
const API_URL = "";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * Fetch a JWT from the /api/token endpoint (server-side signed).
 */
async function getBackendToken(): Promise<string | undefined> {
  try {
    const res = await fetch("/api/token", { credentials: "include" });
    if (!res.ok) return undefined;
    const data = await res.json();
    return data.token;
  } catch {
    return undefined;
  }
}

/**
 * Make an authenticated API request.
 */
export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  // Get a JWT signed for the backend from our token endpoint
  const token = await getBackendToken();

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    },
  });

  // Handle 401 - redirect to login
  if (response.status === 401) {
    if (typeof window !== "undefined") {
      window.location.href = "/login";
    }
    throw new ApiError(401, "Session expired");
  }

  // Handle other errors
  if (!response.ok) {
    const errorText = await response.text();
    let errorMessage: string;
    try {
      const errorJson = JSON.parse(errorText);
      errorMessage = errorJson.detail || errorText;
    } catch {
      errorMessage = errorText;
    }
    throw new ApiError(response.status, errorMessage);
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return null as T;
  }

  return response.json();
}

// =============================================================================
// Task API Functions
// =============================================================================

export interface Task {
  id: number;
  user_id: string;
  title: string;
  description: string | null;
  priority: "HIGH" | "MEDIUM" | "LOW";
  completed: boolean;
  tags: string[];
  due_date: string | null;
  recurrence: "NONE" | "DAILY" | "WEEKLY";
  created_at: string;
  updated_at: string;
  is_overdue: boolean;
}

export interface TaskListResponse {
  tasks: Task[];
  total: number;
  page: number;
  per_page: number;
}

export interface TaskCreateInput {
  title: string;
  description?: string;
  priority?: "HIGH" | "MEDIUM" | "LOW";
  tags?: string[];
  due_date?: string;
  recurrence?: "NONE" | "DAILY" | "WEEKLY";
}

export interface TaskUpdateInput {
  title?: string;
  description?: string;
  priority?: "HIGH" | "MEDIUM" | "LOW";
  tags?: string[];
  due_date?: string;
  recurrence?: "NONE" | "DAILY" | "WEEKLY";
  completed?: boolean;
}

export interface TaskFilters {
  priority?: "HIGH" | "MEDIUM" | "LOW";
  completed?: boolean;
  tag?: string;
  search?: string;
  sort?: "priority" | "due" | "title" | "created";
  page?: number;
  per_page?: number;
}

/**
 * Fetch tasks with optional filters.
 */
export async function fetchTasks(filters: TaskFilters = {}): Promise<TaskListResponse> {
  const params = new URLSearchParams();

  if (filters.priority) params.set("priority", filters.priority);
  if (filters.completed !== undefined) params.set("completed", String(filters.completed));
  if (filters.tag) params.set("tag", filters.tag);
  if (filters.search) params.set("search", filters.search);
  if (filters.sort) params.set("sort", filters.sort);
  if (filters.page) params.set("page", String(filters.page));
  if (filters.per_page) params.set("per_page", String(filters.per_page));

  const queryString = params.toString();
  const endpoint = `/api/v1/tasks${queryString ? `?${queryString}` : ""}`;

  return apiClient<TaskListResponse>(endpoint);
}

/**
 * Create a new task.
 */
export async function createTask(data: TaskCreateInput): Promise<Task> {
  return apiClient<Task>("/api/v1/tasks", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

/**
 * Get a single task by ID.
 */
export async function getTask(id: number): Promise<Task> {
  return apiClient<Task>(`/api/v1/tasks/${id}`);
}

/**
 * Update a task.
 */
export async function updateTask(id: number, data: TaskUpdateInput): Promise<Task> {
  return apiClient<Task>(`/api/v1/tasks/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

/**
 * Delete a task.
 */
export async function deleteTask(id: number): Promise<void> {
  await apiClient<void>(`/api/v1/tasks/${id}`, {
    method: "DELETE",
  });
}

/**
 * Complete a task (with recurrence handling).
 */
export async function completeTask(id: number): Promise<{
  completed_task: Task;
  new_task?: Task;
}> {
  return apiClient(`/api/v1/tasks/${id}/complete`, {
    method: "POST",
  });
}

/**
 * Toggle task completion status.
 */
export async function toggleTask(id: number): Promise<Task> {
  return apiClient<Task>(`/api/v1/tasks/${id}/toggle`, {
    method: "POST",
  });
}

// =============================================================================
// Chat API Functions
// =============================================================================

export interface ToolCallResult {
  tool: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface ChatResponse {
  reply: string;
  tool_calls_made: ToolCallResult[];
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  tool_calls_made: ToolCallResult[] | null;
  created_at: string;
}

export interface MessageListResponse {
  messages: ChatMessage[];
  count: number;
}

/**
 * Send a chat message to the AI assistant.
 */
export async function sendChatMessage(message: string): Promise<ChatResponse> {
  return apiClient<ChatResponse>("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

/**
 * Get chat message history.
 */
export async function getChatHistory(limit?: number): Promise<MessageListResponse> {
  const params = limit ? `?limit=${limit}` : "";
  return apiClient<MessageListResponse>(`/api/v1/chat/messages${params}`);
}
