import { useState } from "react";
import {
    Sparkles,
    UserRound,
    Copy,
    Check,
} from "lucide-react";

function MessageBubble({ message }) {
    const isUser = message.role === "user";
    const [copied, setCopied] = useState(false);

    const copyMessage = async () => {
        try {
            await navigator.clipboard.writeText(message.content);

            setCopied(true);

            window.setTimeout(() => {
                setCopied(false);
            }, 1600);
        } catch (error) {
            console.error("Unable to copy message:", error);
        }
    };

    return (
        <article
            className={`message-row ${isUser ? "message-user" : "message-assistant"
                }`}
        >
            {!isUser && (
                <div className="message-avatar assistant-avatar">
                    <Sparkles size={17} />
                </div>
            )}

            <div className="message-body">
                <div className="message-author">
                    {isUser ? "You" : "inbuilt.ai"}
                </div>

                <div
                    className={`message-content ${isUser ? "user-content" : "assistant-content"
                        }`}
                >
                    {message.content}
                </div>

                {!isUser && (
                    <button
                        type="button"
                        className="message-copy"
                        onClick={copyMessage}
                        aria-label="Copy response"
                        title="Copy response"
                    >
                        {copied ? (
                            <Check size={14} />
                        ) : (
                            <Copy size={14} />
                        )}

                        <span>{copied ? "Copied" : "Copy"}</span>
                    </button>
                )}
            </div>

            {isUser && (
                <div className="message-avatar user-avatar">
                    <UserRound size={17} />
                </div>
            )}
        </article>
    );
}

export default MessageBubble;
