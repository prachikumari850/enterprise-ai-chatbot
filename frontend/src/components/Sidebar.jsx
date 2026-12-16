import {
    Plus,
    Search,
    MessageSquare,
    PanelLeftClose,
    LayoutDashboard,
    Database,
    FileText,
    Settings,
    ChevronDown,
    MoreHorizontal,
    Sparkles
} from "lucide-react";

const chatHistory = [
    "Pending applications summary",
    "Application APP-1001 details",
    "Documents for APP-1005",
    "Approved applications report",
    "Application status overview"
];

function Sidebar() {
    return (
        <aside className="sidebar">

            {/* Brand */}
            <div className="sidebar-header">
                <div className="brand">
                    <div className="brand-icon">
                        <Sparkles size={21} />
                    </div>
                    <span>inbuilt<span className="brand-dot">.</span>ai</span>
                </div>

                <button className="icon-button" aria-label="Collapse sidebar">
                    <PanelLeftClose size={19} />
                </button>
            </div>

            {/* New Chat */}
            <button className="new-chat-button">
                <Plus size={19} />
                <span>New chat</span>
                <span className="shortcut">⌘ K</span>
            </button>

            {/* Search */}
            <button className="sidebar-search">
                <Search size={17} />
                <span>Search conversations</span>
            </button>

            {/* Navigation */}
            <div className="sidebar-section">
                <p className="sidebar-label">WORKSPACE</p>

                <nav className="sidebar-nav">
                    <a href="#" className="nav-item">
                        <LayoutDashboard size={18} />
                        <span>Dashboard</span>
                    </a>

                    <a href="#" className="nav-item active">
                        <MessageSquare size={18} />
                        <span>AI Chat</span>
                        <span className="active-indicator" />
                    </a>

                    <a href="#" className="nav-item">
                        <Database size={18} />
                        <span>Applications</span>
                    </a>

                    <a href="#" className="nav-item">
                        <FileText size={18} />
                        <span>Documents</span>
                    </a>
                </nav>
            </div>

            {/* Chat History */}
            <div className="history-section">
                <div className="history-heading">
                    <p className="sidebar-label">RECENT CHATS</p>
                    <ChevronDown size={15} />
                </div>

                <div className="history-list">
                    {chatHistory.map((chat, index) => (
                        <button className="history-item" key={index}>
                            <MessageSquare size={15} />
                            <span>{chat}</span>
                            <MoreHorizontal className="history-more" size={16} />
                        </button>
                    ))}
                </div>
            </div>

            {/* Bottom Profile */}
            <div className="sidebar-bottom">
                <button className="settings-link">
                    <Settings size={18} />
                    <span>Settings</span>
                </button>

                <div className="profile-card">
                    <div className="profile-avatar">A</div>

                    <div className="profile-info">
                        <span className="profile-name">Admin</span>
                        <span className="profile-workspace">Demo Workspace</span>
                    </div>

                    <MoreHorizontal size={19} />
                </div>
            </div>

        </aside>
    );
}

export default Sidebar;
