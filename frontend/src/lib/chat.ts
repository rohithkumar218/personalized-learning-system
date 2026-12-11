import { apiRequest } from "./api";

export interface ChatStatus {
  configured: boolean;
  provider: string;
  model: string;
  message: string;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  lesson_context_slug: string | null;
  provider: string | null;
  model: string | null;
  created_at: string;
}

export interface ChatConversation {
  id: string;
  title: string;
  lesson_slug: string | null;
  topic_slug: string | null;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface ChatConversationSummary {
  id: string;
  title: string;
  lesson_slug: string | null;
  topic_slug: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
  last_message: string | null;
}

export interface ChatSendResponse {
  conversation: ChatConversation;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}

export function fetchChatStatus(): Promise<ChatStatus> {
  return apiRequest<ChatStatus>("/chat/status");
}

export function fetchConversations(): Promise<ChatConversationSummary[]> {
  return apiRequest<ChatConversationSummary[]>("/chat/conversations");
}

export function fetchConversation(conversationId: string): Promise<ChatConversation> {
  return apiRequest<ChatConversation>(
    `/chat/conversations/${encodeURIComponent(conversationId)}`,
  );
}

export function createConversation(
  title: string | null,
  lessonSlug: string | null,
): Promise<ChatConversation> {
  return apiRequest<ChatConversation>("/chat/conversations", {
    method: "POST",
    body: JSON.stringify({
      title,
      lesson_slug: lessonSlug,
    }),
  });
}

export function sendChatMessage(
  conversationId: string,
  content: string,
  lessonSlug: string | null,
): Promise<ChatSendResponse> {
  return apiRequest<ChatSendResponse>(
    `/chat/conversations/${encodeURIComponent(conversationId)}/messages`,
    {
      method: "POST",
      body: JSON.stringify({
        content,
        lesson_slug: lessonSlug,
      }),
    },
  );
}

export function deleteConversation(conversationId: string): Promise<void> {
  return apiRequest<void>(
    `/chat/conversations/${encodeURIComponent(conversationId)}`,
    { method: "DELETE" },
  );
}

export function submitChatFeedback(
  messageId: number,
  rating: 1 | -1,
): Promise<{ message_id: number; rating: number }> {
  return apiRequest<{ message_id: number; rating: number }>(
    `/chat/messages/${messageId}/feedback`,
    {
      method: "POST",
      body: JSON.stringify({ rating }),
    },
  );
}
