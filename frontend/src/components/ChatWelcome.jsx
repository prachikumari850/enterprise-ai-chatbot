import { useEffect, useRef, useState } from "react";
import {
    Sparkles,
    FileSearch,
    ChartNoAxesCombined,
    FileText,
    ArrowUpRight,
    ChevronDown,
    Paperclip,
    Mic,
    Globe,
    LoaderCircle,
} from "lucide-react";

import MessageBubble from "./chat/MessageBubble";

const suggestions = [
    {
        title: "Explore applications",
        description: "Find and review application records",
        question: "Show me all applications",
        icon: FileSearch,
        color: "blue",
    },
    {
        title: "Analyze application data",
        description: "Get insights and status summaries",
        question: "Give me a summary of application statuses",
        icon: ChartNoAxesCombined,
        color: "purple",
    },
    {
        title: "Find documents",
        description: "Retrieve documents by application",
        question: "Show me the documents for application APP-1001",
        icon: FileText,
        color: "pink",
    },
    {
        title: "Ask anything",
        description: "Get answers from your enterprise data",
        question: "How many applications are pending?",
        icon: Sparkles,
        color: "green",
    },
];

function ChatWelcome({
    conversation,
    loading,
    error,
    onSend,
    onNewChat,
}) {
    const [question, setQuestion] = useState("");
    const messagesEndRef = useRef(null);

    const messages = conversation?.messages || [];
    const hasStarted = messages.length > 0;

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "end",
        });
    }, [messages.length, loading, conversation?.id]);

    useEffect(() => {
        setQuestion("");
    }, [conversation?.id]);

    const handleSubmit = () => {
        if (!question.trim() || loading) return;

        onSend(question);
        setQuestion("");
    };

    const handleKeyDown = (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            handleSubmit();
        }
    };

    return (
        <section
            className={`chat-welcome ${hasStarted ? "chat-mode" : "welcome-mode"
                }`}
        >
            <div
                className={`welcome-content ${hasStarted ? "conversation-layout" : ""
                    }`}
            >
                {hasStarted ? (
                    <div className="conversation-header">
                        <div>
                            <span className="conversation-title">
                                {conversation?.title || "AI Chat"}
                            </span>

                            <span className="conversation-subtitle">
                                Enterprise data · Demo Workspace
                            </span>
                        </div>

                        <button
                            type="button"
                            className="new-conversation-button"
                            onClick={onNewChat}
                        >
                            <Sparkles size={15} />
                            New chat
                        </button>
                    </div>
                ) : (
                    <>
                        <div className="welcome-badge">
                            <Sparkles size={14} />
                            <span>YOUR ENTERPRISE AI ASSISTANT</span>
                        </div>

                        <h1>
                            Where knowledge
                            <br />
                            meets <span>intelligence.</span>
                        </h1>

                        <p className="welcome-description">
                            Ask questions about your applications and documents.
                            Get accurate answers from your enterprise data.
                        </p>
                    </>
                )}

                {hasStarted && (
                    <div className="conversation-messages">
                        {messages.map((message) => (
                            <MessageBubble
                                key={message.id}
                                message={message}
                            />
                        ))}

                        {loading && (
                            <div className="message-row message-assistant">
                                <div className="message-avatar assistant-avatar">
                                    <Sparkles size={17} />
                                </div>

                                <div className="message-body">
                                    <div className="message-author">
                                        inbuilt.ai
                                    </div>

                                    <div className="message-content assistant-content thinking-indicator">
                                        <LoaderCircle size={16} className="spin" />
                                        Thinking…
                                    </div>
                                </div>
                            </div>
                        )}

                        {error && (
                            <div className="chat-error">{error}</div>
                        )}

                        <div ref={messagesEndRef} />
                    </div>
                )}

                <div
                    className={`prompt-container ${hasStarted ? "composer-docked" : ""
                        }`}
                >
                    <textarea
                        className="welcome-prompt"
                        placeholder="Ask anything about your applications..."
                        rows={hasStarted ? 2 : 3}
                        value={question}
                        onChange={(event) =>
                            setQuestion(event.target.value)
                        }
                        onKeyDown={handleKeyDown}
                        disabled={loading}
                        aria-label="Message inbuilt.ai"
                    />

                    <div className="prompt-toolbar">
                        <div className="prompt-tools">
                            <button
                                type="button"
                                className="prompt-tool"
                                disabled
                                title="File upload will be added later"
                                aria-label="Attach file"
                            >
                                <Paperclip size={18} />
                            </button>

                            <button
                                type="button"
                                className="prompt-tool source-selector"
                                title="Currently querying enterprise data"
                            >
                                <Globe size={18} />
                                <span>Enterprise data</span>
                                <ChevronDown size={14} />
                            </button>
                        </div>

                        <div className="prompt-actions">
                            <button
                                type="button"
                                className="prompt-tool"
                                disabled
                                title="Voice input will be added later"
                                aria-label="Voice input"
                            >
                                <Mic size={18} />
                            </button>

                            <button
                                type="button"
                                className="send-button"
                                onClick={handleSubmit}
                                disabled={loading || !question.trim()}
                                aria-label="Send message"
                            >
                                {loading ? (
                                    <LoaderCircle
                                        size={20}
                                        className="spin"
                                    />
                                ) : (
                                    <ArrowUpRight size={20} />
                                )}
                            </button>
                        </div>
                    </div>
                </div>

                {!hasStarted && (
                    <>
                        <div className="suggestions-heading">
                            <span>GET STARTED</span>
                            <span className="suggestions-line" />
                            <span>TRY ASKING</span>
                        </div>

                        <div className="suggestion-grid">
                            {suggestions.map((item) => {
                                const Icon = item.icon;

                                return (
                                    <button
                                        type="button"
                                        className={`suggestion-card ${item.color}`}
                                        key={item.title}
                                        onClick={() => onSend(item.question)}
                                    >
                                        <div className="suggestion-icon">
                                            <Icon size={21} />
                                        </div>

                                        <div className="suggestion-text">
                                            <h3>{item.title}</h3>
                                            <p>{item.description}</p>
                                        </div>

                                        <ArrowUpRight
                                            className="suggestion-arrow"
                                            size={17}
                                        />
                                    </button>
                                );
                            })}
                        </div>

                        <div className="welcome-footer">
                            <Sparkles size={14} />
                            <span>
                                Powered by inbuilt.ai · Your data stays within
                                your workspace
                            </span>
                        </div>
                    </>
                )}

                {hasStarted && (
                    <div className="conversation-footer">
                        AI-generated responses may require verification.
                    </div>
                )}
            </div>
        </section>
    );
}

export default ChatWelcome;
