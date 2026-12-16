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
    User
} from "lucide-react";
import MessageBubble from "./chat/MessageBubble";

const API_URL = "http://127.0.0.1:8000/api/chat/";

const suggestions = [
    {
        title: "Explore applications",
        description: "Find and review application records",
        question: "Show me all applications",
        icon: FileSearch,
        color: "blue"
    },
    {
        title: "Analyze application data",
        description: "Get insights and status summaries",
        question: "Give me a summary of application statuses",
        icon: ChartNoAxesCombined,
        color: "purple"
    },
    {
        title: "Find documents",
        description: "Retrieve documents by application",
        question: "Show me the documents for application APP-1001",
        icon: FileText,
        color: "pink"
    },
    {
        title: "Ask anything",
        description: "Get answers from your enterprise data",
        question: "How many applications are pending?",
        icon: Sparkles,
        color: "green"
    }
];

function ChatWelcome() {
    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [hasStarted, setHasStarted] = useState(false);

    const messagesEndRef = useRef(null);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth"
        });
    }, [messages, loading]);

    const sendMessage = async (text = question) => {
        const userQuestion = text.trim();

        if (!userQuestion || loading) return;

        setHasStarted(true);
        setQuestion("");
        setError("");

        setMessages((previous) => [
            ...previous,
            { role: "user", content: userQuestion }
        ]);

        setLoading(true);

        try {
            const response = await fetch(API_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: userQuestion
                })
            });

            if (!response.ok) {
                throw new Error(`Server error: ${response.status}`);
            }

            const data = await response.json();

            if (!data.answer) {
                throw new Error("The server returned an empty response.");
            }

            setMessages((previous) => [
                ...previous,
                { role: "assistant", content: data.answer }
            ]);
        } catch (err) {
            setError(
                err.message === "Failed to fetch"
                    ? "Cannot connect to the backend. Check that FastAPI is running."
                    : err.message
            );
        } finally {
            setLoading(false);
        }
    };

    const startNewChat = () => {
        setMessages([]);
        setQuestion("");
        setError("");
        setHasStarted(false);
    };

    const handleKeyDown = (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    };

    return (
        <section className={`chat-welcome ${hasStarted ? "chat-mode" : ""}`}>
            <div className={`welcome-content ${hasStarted ? "conversation-layout" : ""}`}>

                {!hasStarted && (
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
                    <div className="conversation-header">
                        <div>
                            <span className="conversation-title">AI Chat</span>
                            <span className="conversation-subtitle">
                                Enterprise AI Assistant
                            </span>
                        </div>

                        <button
                            type="button"
                            className="new-conversation-button"
                            onClick={startNewChat}
                        >
                            <Sparkles size={15} />
                            New chat
                        </button>
                    </div>
                )}

                {hasStarted && (
                    <div className="conversation-messages">
                        {messages.map((message, index) => (
                            <MessageBubble
                                key={index}
                                message={message}
                            />
                        ))}

                        {loading && (
                            <div className="message-row message-assistant">
                                <div className="message-avatar assistant-avatar">
                                    <Sparkles size={17} />
                                </div>

                                <div className="message-body">
                                    <div className="message-author">inbuilt.ai</div>
                                    <div className="message-content assistant-content">
                                        <LoaderCircle size={16} className="spin" />
                                        {" "}Thinking...
                                    </div>
                                </div>
                            </div>
                        )}

                        {error && <div className="chat-error">{error}</div>}

                        <div ref={messagesEndRef} />
                    </div>
                )}

                <div className="prompt-container">
                    <textarea
                        className="welcome-prompt"
                        placeholder="Ask anything about your applications..."
                        rows={3}
                        value={question}
                        onChange={(event) => setQuestion(event.target.value)}
                        onKeyDown={handleKeyDown}
                        disabled={loading}
                    />

                    <div className="prompt-toolbar">
                        <div className="prompt-tools">
                            <button
                                type="button"
                                className="prompt-tool"
                                aria-label="Attach file"
                                disabled
                                title="File upload will be added later"
                            >
                                <Paperclip size={18} />
                            </button>

                            <button type="button" className="prompt-tool">
                                <Globe size={18} />
                                <span>Enterprise data</span>
                                <ChevronDown size={14} />
                            </button>
                        </div>

                        <div className="prompt-actions">
                            <button
                                type="button"
                                className="prompt-tool"
                                aria-label="Voice input"
                                disabled
                                title="Voice input will be added later"
                            >
                                <Mic size={18} />
                            </button>

                            <button
                                type="button"
                                className="send-button"
                                onClick={() => sendMessage()}
                                disabled={loading || !question.trim()}
                                aria-label="Send message"
                            >
                                {loading ? (
                                    <LoaderCircle size={20} className="spin" />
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
                                        onClick={() => sendMessage(item.question)}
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
                                Powered by inbuilt.ai · Your data stays within your workspace
                            </span>
                        </div>
                    </>
                )}

                {hasStarted && (
                    <div className="conversation-footer">
                        Powered by inbuilt.ai · Your data stays within your workspace
                    </div>
                )}

            </div>
        </section>
    );
}

export default ChatWelcome;
