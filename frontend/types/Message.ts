type MessageType = "valid" | "error";

export type Message = {
  type?: MessageType;
  id: string;
  role: "user" | "assistant";
  content: string;
  showCommentBox?: boolean;
  comment?: string;
  status?: "loading";
  feedbackState?: {
    thumbsUp: boolean;
    thumbsDown: boolean;
    copied: boolean;
  };
};