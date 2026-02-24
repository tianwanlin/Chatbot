"use client";

import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import { v4 as uuidv4 } from "uuid";
import AssistantActions from "../components/AssistantActions";
import ChatInput from "../components/ChatInput";
import { Message } from "../types/Message";

export default function Home() {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [sessionId, setSessionId] = useState<string>("");
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const storedId = localStorage.getItem("chat_session_id");
    const id = storedId ?? uuidv4();
    localStorage.setItem("chat_session_id", id);
    setSessionId(id);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // ------------------- Send Message -------------------
  async function sendMessage(existingQuery?: string, replaceIdx?: number) {
    const userQuery = existingQuery ?? query;
    if (!userQuery.trim()) return;

    // Add user message
    if (!existingQuery) {
      const userMessage: Message = {
        type: "valid",
        id: uuidv4(),
        role: "user",
        content: userQuery,
      };
      setMessages(prev => [...prev, userMessage]);
      setQuery("");
    }

    // Add typing message
    const typingId = uuidv4();
    const typingMessage: Message = {
      type: "valid",
      id: typingId,
      role: "assistant",
      content: "Visor is typing...",
      status: "loading",
    };

    setMessages(prev => {
      if (replaceIdx !== undefined) {
        const updated = [...prev];
        updated[replaceIdx] = typingMessage;
        return updated;
      }
      return [...prev, typingMessage];
    });

    try {
      const res = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: userQuery, session_id: sessionId }),
      });

      if (!res.ok) throw new Error("Failed to fetch AI response");

      const data = await res.json();
      const aiMessageId = data.messageId || typingId;

      setMessages(prev =>
        prev.map(m =>
          m.id === typingId
            ? {
                ...m,
                id: aiMessageId,
                type: "valid",
                status: undefined,
                content: data.response,
                feedbackState: {
                  thumbsUp: false,
                  thumbsDown: false,
                  copied: false,
                },
              }
            : m
        )
      );

    } catch (err) {
      console.error(err);
      setMessages(prev =>
        prev.map(m =>
          m.id === typingId
            ? {
                ...m,
                type: "error",
                status: undefined,
                content: "Something went wrong. Please try again.",
              }
            : m
        )
      );
    }
  }

  // ------------------- Feedback -------------------
  async function sendFeedback(
    msg: Message,
    feedback: "good" | "bad" | "none",
    comment?: string
  ) {
    try {
      await fetch("/api/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messageId: msg.id,
        feedback,
        comment: feedback === "bad" ? comment ?? "" : null,
        content: msg.content,
        sessionId,
      }),
    });
    } catch (err) {
      console.error("Failed to send feedback:", err);
    }
  }

  function toggleThumbsUp(msg: Message) {
    const isTurningOn = !msg.feedbackState?.thumbsUp;

    setMessages(prev =>
      prev.map(m =>
        m.id === msg.id
          ? {
              ...m,
              feedbackState: {
                ...m.feedbackState!,
                thumbsUp: isTurningOn,
                thumbsDown: false,
              },
              showCommentBox: false,
            }
          : m
      )
    );

    if (isTurningOn) {
      sendFeedback(msg, "good");
    } else {
      sendFeedback(msg, "none"); 
    }
  }


  function toggleThumbsDown(msg: Message) {
    const isTurningOn = !msg.feedbackState?.thumbsDown;

    setMessages(prev =>
      prev.map(m =>
        m.id === msg.id
          ? {
              ...m,
              feedbackState: {
                ...m.feedbackState!,
                thumbsUp: false,
                thumbsDown: isTurningOn,
              },
              showCommentBox: isTurningOn,
            }
          : m
      )
    );

    if (isTurningOn) {
      sendFeedback(msg, "bad");
    } else {
      sendFeedback(msg, "none"); 
    }
  }

  // ------------------- Copy / Regenerate -------------------
  function copyToClipboard(msg: Message) {
    navigator.clipboard.writeText(msg.content);
    setMessages(prev =>
      prev.map(m =>
        m.id === msg.id ? { ...m, feedbackState: { ...m.feedbackState!, copied: true } } : m
      )
    );
    setTimeout(() =>
      setMessages(prev =>
        prev.map(m =>
          m.id === msg.id ? { ...m, feedbackState: { ...m.feedbackState!, copied: false } } : m
        )
      ), 2000
    );
  }

  function regenerateAnswer(msg: Message) {
    const assistantIdx = messages.findIndex(m => m.id === msg.id);
    if (assistantIdx === -1) return;

    const userIdx = [...messages]
      .slice(0, assistantIdx)
      .reverse()
      .findIndex(m => m.role === "user");

    if (userIdx === -1) return;

    const actualUserIdx = assistantIdx - 1 - userIdx;
    const userMessage = messages[actualUserIdx];

    setMessages(prev => prev.slice(0, actualUserIdx + 1));
    sendMessage(userMessage.content, assistantIdx);
  }

  return (
    <main className="mx-auto p-6 bg-blue-50 h-screen flex flex-col">
      <h1 className="text-3xl font-semibold mb-6 text-gray-800 text-center">
        Visor Chatbot
      </h1>

      <div className="flex flex-col flex-1 border border-gray-300 rounded-lg p-4 overflow-y-auto bg-white shadow-sm mb-4">
        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center">
            <img src="/chatbotProfile.png" alt="avatar" className="w-12 h-12 rounded-full mb-2" />
            <p className="italic">Ask me anything!</p>
          </div>
        ) : (
          messages.map(m => (
            <div key={m.id} className={`mb-3 flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`flex ${m.role === "user" ? "flex-row-reverse" : "flex-row"} max-w-[70%]`}>
                <img
                  src={m.role === "user" ? "/userProfile.png" : "/chatbotProfile.png"}
                  alt="avatar"
                  className="w-8 h-8 rounded-full mr-2 ml-2 mt-1 outline"
                />
                <div className="flex flex-col">
                  <div className={`px-4 py-2 rounded-lg break-words ${m.role === "user" ? "bg-blue-100" : "bg-gray-100"} ${m.status === "loading" ? "italic animate-pulse" : ""}`}>
                    <ReactMarkdown
                      components={{
                        h2: ({node, ...props}) => <h2 className="text-xl font-bold mb-1" {...props} />,
                        h3: ({node, ...props}) => <h3 className="text-lg font-semibold mb-1" {...props} />,
                        li: ({node, ...props}) => <li className="ml-4 list-disc mb-1" {...props} />,
                        a: ({ href, children }) => (
                          <a href={href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-600 underline hover:text-blue-800"
                          >
                            {children}
                          </a>
                        )
                      }}
                    >
                      {m.content}
                    </ReactMarkdown>
                  </div>
                  {m.role === "assistant" && m.type === "valid" && m.status !== "loading" && (
                    <AssistantActions
                      message={m}
                      onCopy={() => copyToClipboard(m)}
                      onThumbsUp={() => toggleThumbsUp(m)}
                      onThumbsDown={() => toggleThumbsDown(m)}
                      onRegenerate={() => regenerateAnswer(m)}
                      onCloseComment={() =>
                        setMessages(prev => prev.map(msg2 => msg2 === m ? { ...msg2, showCommentBox: false } : msg2))
                      }
                      onCommentChange={value =>
                        setMessages(prev => prev.map(msg2 => msg2 === m ? { ...msg2, comment: value } : msg2))
                      }
                      onSubmitComment={() => sendFeedback(m, "bad" , m.comment)}
                    />
                  )}
                </div>
              </div>
            </div>
          ))
        )}
        <div ref={chatEndRef} />
      </div>

      <ChatInput value={query} onChange={setQuery} onSend={() => sendMessage()} />
    </main>
  );
}
