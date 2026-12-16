import {
    Paperclip,
    ArrowUp,
    Mic,
    Sparkles
} from "lucide-react";

function PromptInput({ value, onChange, onSend, loading = false }) {
    const handleKeyDown = (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            onSend();
        }
    };

    return (
        <div className="chat-input-container">
            <textarea
                value={value}
                onChange={(event) => onChange(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Message inbuilt.ai..."
                rows={1}
                disabled={loading}
            />

            <div className="chat-input-footer">
                <div className="input-left-actions">
                    <button type="button" aria-label="Attach file">
                        <Paperclip size={18} />
                    </button>

                    <span className="input-mode">
                        <Sparkles size={14} />
                        Enterprise AI
                    </span>
                </div>

                <div className="input-right-actions">
                    <button type="button" aria-label="Voice input">
                        <Mic size={18} />
                    </button>

                    <button
                        type="button"
                        className="chat-send-button"
                        onClick={onSend}
                        disabled={loading || !value.trim()}
                        aria-label="Send message"
                    >
                        <ArrowUp size={19} />
                    </button>
                </div>
            </div>
        </div>
    );
}

export default PromptInput;
