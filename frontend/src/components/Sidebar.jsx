import { useMemo, useState } from "react";
import {
    Plus,
    Search,
    MessageSquare,
    PanelLeftClose,
    PanelLeftOpen,
    LayoutDashboard,
    Database,
    FileText,
    Settings,
    ChevronDown,
    MoreHorizontal,
    Sparkles,
    X,
    Pencil,
    Trash2,
    UserRound,
} from "lucide-react";

function groupConversations(conversations) {
    const now = new Date();

    const startToday = new Date(
        now.getFullYear(),
        now.getMonth(),
        now.getDate()
    );

    const sevenDaysAgo = new Date(startToday);
    sevenDaysAgo.setDate(sevenDaysAgo.getDate() - 7);

    const groups = {
        Today: [],
        "Previous 7 days": [],
        Older: [],
    };

    conversations.forEach((chat) => {
        const date = new Date(chat.updatedAt || chat.createdAt);

        if (date >= startToday) {
            groups.Today.push(chat);
        } else if (date >= sevenDaysAgo) {
            groups["Previous 7 days"].push(chat);
        } else {
            groups.Older.push(chat);
        }
    });

    return groups;
}

const navItems = [
    {
        id: "dashboard",
        label: "Dashboard",
        icon: LayoutDashboard,
    },
    {
        id: "chat",
        label: "AI Chat",
        icon: MessageSquare,
    },
    {
        id: "applications",
        label: "Applications",
        icon: Database,
    },
    {
        id: "documents",
        label: "Documents",
        icon: FileText,
    },
];

function Sidebar({
    conversations = [],
    activeConversationId,
    activeView,
    collapsed,
    searchQuery,
    onSearchChange,
    onNewChat,
    onSelectConversation,
    onSelectView,
    onToggleCollapse,
    onRenameConversation,
    onDeleteConversation,
    mobileOpen,
    onCloseMobile,
}) {
    const [searchOpen, setSearchOpen] = useState(false);
    const [recentOpen, setRecentOpen] = useState(true);
    const [openMenuId, setOpenMenuId] = useState(null);
    const [collapsedGroups, setCollapsedGroups] = useState({});

    const filteredConversations = useMemo(() => {
        const query = searchQuery.trim().toLowerCase();

        if (!query) return conversations;

        return conversations.filter(
            (chat) =>
                chat.title.toLowerCase().includes(query) ||
                chat.messages.some((message) =>
                    message.content.toLowerCase().includes(query)
                )
        );
    }, [conversations, searchQuery]);

    const groups = useMemo(
        () => groupConversations(filteredConversations),
        [filteredConversations]
    );

    const handleRename = (chat) => {
        const title = window.prompt(
            "Rename conversation",
            chat.title
        );

        if (title !== null) {
            onRenameConversation(chat.id, title);
        }

        setOpenMenuId(null);
    };

    const handleDelete = (chat) => {
        if (
            window.confirm(
                `Delete "${chat.title}"? This cannot be undone.`
            )
        ) {
            onDeleteConversation(chat.id);
        }

        setOpenMenuId(null);
    };

    const renderChatGroup = (label, chats) => {
        if (!chats.length) return null;

        const isGroupCollapsed = Boolean(collapsedGroups[label]);

        return (
            <div className="history-group" key={label}>
                <button
                    className="history-group-heading"
                    onClick={() =>
                        setCollapsedGroups((old) => ({
                            ...old,
                            [label]: !old[label],
                        }))
                    }
                >
                    <span>{label}</span>

                    <ChevronDown
                        size={13}
                        className={isGroupCollapsed ? "chevron-closed" : ""}
                    />
                </button>

                {!isGroupCollapsed &&
                    chats.map((chat) => (
                        <div
                            className={`history-item-wrap ${chat.id === activeConversationId ? "selected" : ""
                                }`}
                            key={chat.id}
                        >
                            <button
                                className="history-item"
                                onClick={() => onSelectConversation(chat.id)}
                                title={chat.title}
                            >
                                <MessageSquare size={15} />
                                <span>{chat.title || "New chat"}</span>
                            </button>

                            <button
                                className="history-more-button"
                                aria-label={`Options for ${chat.title}`}
                                onClick={() =>
                                    setOpenMenuId(
                                        openMenuId === chat.id ? null : chat.id
                                    )
                                }
                            >
                                <MoreHorizontal size={16} />
                            </button>

                            {openMenuId === chat.id && (
                                <div className="history-menu">
                                    <button onClick={() => handleRename(chat)}>
                                        <Pencil size={14} />
                                        Rename
                                    </button>

                                    <button
                                        className="danger-action"
                                        onClick={() => handleDelete(chat)}
                                    >
                                        <Trash2 size={14} />
                                        Delete
                                    </button>
                                </div>
                            )}
                        </div>
                    ))}
            </div>
        );
    };

    return (
        <aside
            className={`sidebar ${collapsed ? "is-collapsed" : ""
                } ${mobileOpen ? "mobile-open" : ""}`}
        >
            <div className="sidebar-header">
                <button
                    className="brand brand-button"
                    onClick={() => onSelectView("chat")}
                    aria-label="Go to AI Chat"
                >
                    <span className="brand-icon">
                        <Sparkles size={21} />
                    </span>

                    {!collapsed && (
                        <span>
                            inbuilt<span className="brand-dot">.</span>ai
                        </span>
                    )}
                </button>

                <button
                    className="icon-button collapse-button"
                    onClick={onToggleCollapse}
                    aria-label={
                        collapsed ? "Expand sidebar" : "Collapse sidebar"
                    }
                    title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                >
                    {collapsed ? (
                        <PanelLeftOpen size={19} />
                    ) : (
                        <PanelLeftClose size={19} />
                    )}
                </button>

                <button
                    className="icon-button mobile-close-button"
                    onClick={onCloseMobile}
                    aria-label="Close sidebar"
                >
                    <X size={19} />
                </button>
            </div>

            <div className="sidebar-actions">
                <button
                    className="new-chat-button"
                    onClick={onNewChat}
                    title="New chat (Ctrl+K)"
                >
                    <Plus size={19} />

                    {!collapsed && (
                        <>
                            <span>New chat</span>
                            <span className="shortcut">Ctrl K</span>
                        </>
                    )}
                </button>

                {!collapsed && (
                    <div
                        className={`sidebar-search-wrap ${searchOpen ? "search-active" : ""
                            }`}
                    >
                        <Search size={17} />

                        <input
                            value={searchQuery}
                            onFocus={() => setSearchOpen(true)}
                            onChange={(event) =>
                                onSearchChange(event.target.value)
                            }
                            placeholder="Search conversations"
                            aria-label="Search conversations"
                        />

                        {searchQuery && (
                            <button
                                onClick={() => {
                                    onSearchChange("");
                                    setSearchOpen(false);
                                }}
                                aria-label="Clear search"
                            >
                                <X size={14} />
                            </button>
                        )}
                    </div>
                )}

                {collapsed && (
                    <button
                        className="collapsed-search"
                        onClick={onToggleCollapse}
                        title="Expand to search"
                    >
                        <Search size={18} />
                    </button>
                )}
            </div>

            <div className="sidebar-section">
                {!collapsed && (
                    <p className="sidebar-label">WORKSPACE</p>
                )}

                <nav className="sidebar-nav">
                    {navItems.map(({ id, label, icon: Icon }) => (
                        <button
                            key={id}
                            className={`nav-item ${activeView === id ? "active" : ""
                                }`}
                            onClick={() => onSelectView(id)}
                            title={collapsed ? label : undefined}
                        >
                            <Icon size={18} />

                            {!collapsed && <span>{label}</span>}

                            {!collapsed && activeView === id && (
                                <span className="active-indicator" />
                            )}
                        </button>
                    ))}
                </nav>
            </div>

            <div className="history-section">
                {!collapsed && (
                    <>
                        <button
                            className="history-heading"
                            onClick={() =>
                                setRecentOpen((value) => !value)
                            }
                        >
                            <span className="sidebar-label">
                                RECENT CHATS
                            </span>

                            <ChevronDown
                                size={15}
                                className={recentOpen ? "" : "chevron-closed"}
                            />
                        </button>

                        {recentOpen && (
                            <div className="history-list">
                                {searchQuery.trim() ? (
                                    filteredConversations.length ? (
                                        filteredConversations.map((chat) => (
                                            <div
                                                className={`history-item-wrap ${chat.id === activeConversationId
                                                    ? "selected"
                                                    : ""
                                                    }`}
                                                key={chat.id}
                                            >
                                                <button
                                                    className="history-item"
                                                    onClick={() =>
                                                        onSelectConversation(chat.id)
                                                    }
                                                >
                                                    <MessageSquare size={15} />
                                                    <span>{chat.title}</span>
                                                </button>

                                                <button
                                                    className="history-more-button"
                                                    onClick={() =>
                                                        setOpenMenuId(
                                                            openMenuId === chat.id
                                                                ? null
                                                                : chat.id
                                                        )
                                                    }
                                                    aria-label="Conversation options"
                                                >
                                                    <MoreHorizontal size={16} />
                                                </button>

                                                {openMenuId === chat.id && (
                                                    <div className="history-menu">
                                                        <button
                                                            onClick={() => handleRename(chat)}
                                                        >
                                                            <Pencil size={14} />
                                                            Rename
                                                        </button>

                                                        <button
                                                            className="danger-action"
                                                            onClick={() => handleDelete(chat)}
                                                        >
                                                            <Trash2 size={14} />
                                                            Delete
                                                        </button>
                                                    </div>
                                                )}
                                            </div>
                                        ))
                                    ) : (
                                        <p className="no-search-results">
                                            No matching conversations
                                        </p>
                                    )
                                ) : (
                                    <>
                                        {renderChatGroup("Today", groups.Today)}

                                        {renderChatGroup(
                                            "Previous 7 days",
                                            groups["Previous 7 days"]
                                        )}

                                        {renderChatGroup("Older", groups.Older)}

                                        {!conversations.length && (
                                            <p className="history-empty">
                                                Your conversations will appear here.
                                            </p>
                                        )}
                                    </>
                                )}
                            </div>
                        )}
                    </>
                )}
            </div>

            <div className="sidebar-bottom">
                <button
                    className={`settings-link ${activeView === "settings" ? "active" : ""
                        }`}
                    onClick={() => onSelectView("settings")}
                    title={collapsed ? "Settings" : undefined}
                >
                    <Settings size={18} />

                    {!collapsed && <span>Settings</span>}
                </button>

                <button
                    className="profile-card"
                    onClick={() => onSelectView("profile")}
                    title="Admin profile"
                >
                    <span className="profile-avatar">A</span>

                    {!collapsed && (
                        <span className="profile-info">
                            <strong className="profile-name">Admin</strong>
                            <span className="profile-workspace">
                                Demo Workspace
                            </span>
                        </span>
                    )}

                    {!collapsed && <MoreHorizontal size={19} />}

                    {collapsed && <UserRound size={16} />}
                </button>
            </div>
        </aside>
    );
}

export default Sidebar;
