import { useCallback, useEffect, useMemo, useState } from "react";
import Sidebar from "./components/Sidebar";
import ChatWelcome from "./components/ChatWelcome";
import "./App.css";

const STORAGE_KEY = "inbuilt.ai.workspace.v1";
const API_BASE = "http://127.0.0.1:8000";

function createConversation() {
  const now = new Date().toISOString();

  return {
    id: crypto.randomUUID(),
    title: "New chat",
    createdAt: now,
    updatedAt: now,
    messages: [],
  };
}

function readWorkspace() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));

    if (saved && Array.isArray(saved.conversations)) {
      return {
        conversations: saved.conversations,
        activeConversationId: saved.activeConversationId ?? null,
        activeView: saved.activeView ?? "chat",
        sidebarCollapsed: Boolean(saved.sidebarCollapsed),
      };
    }
  } catch (error) {
    console.warn("Could not restore inbuilt.ai workspace:", error);
  }

  return {
    conversations: [],
    activeConversationId: null,
    activeView: "chat",
    sidebarCollapsed: false,
  };
}

function makeTitle(prompt) {
  const clean = prompt.replace(/\s+/g, " ").trim();

  return clean.length > 38
    ? `${clean.slice(0, 38).trim()}…`
    : clean || "New chat";
}

function WorkspaceView({ view }) {
  const [stats, setStats] = useState(null);
  const [applications, setApplications] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadViewData() {
      if (!["dashboard", "applications", "documents"].includes(view)) {
        return;
      }

      setLoading(true);
      setError("");

      try {
        if (view === "dashboard" || view === "applications") {
          const [statsResponse, applicationsResponse] = await Promise.all([
            fetch(`${API_BASE}/api/applications/stats`),
            fetch(`${API_BASE}/api/applications/`),
          ]);

          if (!statsResponse.ok || !applicationsResponse.ok) {
            throw new Error(
              "Unable to load application data from the backend."
            );
          }

          const [statsData, applicationsData] = await Promise.all([
            statsResponse.json(),
            applicationsResponse.json(),
          ]);

          if (!cancelled) {
            setStats(statsData);
            setApplications(applicationsData);
          }
        }

        if (view === "documents") {
          const appResponse = await fetch(
            `${API_BASE}/api/applications/`
          );

          if (!appResponse.ok) {
            throw new Error("Unable to load applications.");
          }

          const apps = await appResponse.json();

          const results = await Promise.all(
            apps.map(async (app) => {
              const response = await fetch(
                `${API_BASE}/api/applications/${app.id}/documents`
              );

              if (!response.ok) return [];

              const data = await response.json();

              return (data.documents || []).map((doc) => ({
                ...doc,
                application_number: data.application_number,
              }));
            })
          );

          if (!cancelled) {
            setDocuments(results.flat());
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Something went wrong.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadViewData();

    return () => {
      cancelled = true;
    };
  }, [view]);

  if (view === "settings") {
    return (
      <section className="workspace-page">
        <div className="page-heading">
          <div>
            <span className="eyebrow">WORKSPACE</span>
            <h1>Settings</h1>
            <p>Workspace preferences for the inbuilt.ai demo.</p>
          </div>
        </div>

        <div className="settings-grid">
          <article className="surface-card">
            <h2>Workspace</h2>
            <p className="muted">Acme Technologies</p>

            <div className="setting-row">
              <span>Workspace name</span>
              <strong>Acme Technologies</strong>
            </div>

            <div className="setting-row">
              <span>Environment</span>
              <strong>Local demo</strong>
            </div>
          </article>

          <article className="surface-card">
            <h2>AI assistant</h2>
            <p className="muted">
              Current local model configuration.
            </p>

            <div className="setting-row">
              <span>Provider</span>
              <strong>Ollama</strong>
            </div>

            <div className="setting-row">
              <span>Chat model</span>
              <strong>llama3.2:3b</strong>
            </div>

            <div className="setting-row">
              <span>Knowledge source</span>
              <strong>Enterprise data</strong>
            </div>
          </article>
        </div>

        <p className="page-note">
          Authentication, user permissions, and persistent server-side
          settings are not configured in this demo yet.
        </p>
      </section>
    );
  }

  if (view === "profile") {
    return (
      <section className="workspace-page">
        <div className="page-heading">
          <div>
            <span className="eyebrow">ACCOUNT</span>
            <h1>Admin profile</h1>
            <p>Demo workspace account details.</p>
          </div>
        </div>

        <article className="surface-card profile-detail">
          <div className="large-avatar">A</div>

          <div>
            <h2>Admin</h2>
            <p className="muted">
              Demo Workspace · Acme Technologies
            </p>
          </div>
        </article>

        <p className="page-note">
          This is a local demo profile. Sign-in and account management
          will be added with authentication.
        </p>
      </section>
    );
  }

  if (loading) {
    return (
      <section className="workspace-page">
        <div className="loading-state">
          Loading workspace data…
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="workspace-page">
        <div className="error-banner">{error}</div>
      </section>
    );
  }

  if (view === "dashboard") {
    const pending =
      stats?.status_breakdown?.find(
        (item) => item.status?.toLowerCase() === "pending"
      )?.count ?? 0;

    const underReview =
      stats?.status_breakdown?.find(
        (item) => item.status?.toLowerCase() === "under review"
      )?.count ?? 0;

    const approved =
      stats?.status_breakdown?.find(
        (item) => item.status?.toLowerCase() === "approved"
      )?.count ?? 0;

    return (
      <section className="workspace-page">
        <div className="page-heading">
          <div>
            <span className="eyebrow">ACME TECHNOLOGIES</span>
            <h1>Dashboard</h1>
            <p>Overview of your enterprise applications.</p>
          </div>
        </div>

        <div className="stats-grid">
          <StatCard
            label="Total applications"
            value={stats?.total_applications ?? 0}
            tone="purple"
          />

          <StatCard
            label="Pending"
            value={pending}
            tone="orange"
          />

          <StatCard
            label="Under review"
            value={underReview}
            tone="blue"
          />

          <StatCard
            label="Approved"
            value={approved}
            tone="green"
          />
        </div>

        <ApplicationsTable applications={applications.slice(0, 5)} />
      </section>
    );
  }

  if (view === "applications") {
    return (
      <section className="workspace-page">
        <div className="page-heading">
          <div>
            <span className="eyebrow">WORKSPACE DATA</span>
            <h1>Applications</h1>
            <p>
              Browse application records from your enterprise database.
            </p>
          </div>
        </div>

        <div className="stats-grid compact-stats">
          <StatCard
            label="Total applications"
            value={stats?.total_applications ?? 0}
            tone="purple"
          />

          {(stats?.status_breakdown || []).map((item) => (
            <StatCard
              key={item.status}
              label={item.status}
              value={item.count}
              tone="blue"
            />
          ))}
        </div>

        <ApplicationsTable applications={applications} />
      </section>
    );
  }

  if (view === "documents") {
    return (
      <section className="workspace-page">
        <div className="page-heading">
          <div>
            <span className="eyebrow">WORKSPACE FILES</span>
            <h1>Documents</h1>
            <p>
              Document metadata associated with application records.
            </p>
          </div>
        </div>

        {documents.length ? (
          <div className="table-card">
            <table>
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Application</th>
                  <th>Type</th>
                  <th>Uploaded</th>
                </tr>
              </thead>

              <tbody>
                {documents.map((doc) => (
                  <tr key={`${doc.id}-${doc.application_number}`}>
                    <td>{doc.file_name}</td>
                    <td>{doc.application_number}</td>
                    <td>{doc.file_type || "—"}</td>
                    <td>
                      {doc.uploaded_at
                        ? new Date(doc.uploaded_at).toLocaleDateString()
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">
            No document metadata was returned for the current applications.
          </div>
        )}

        <p className="page-note">
          This view displays document metadata. Actual file preview/download
          depends on a configured file-storage URL.
        </p>
      </section>
    );
  }

  return null;
}

function StatCard({ label, value, tone }) {
  return (
    <article className={`stat-card ${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

function ApplicationsTable({ applications }) {
  if (!applications?.length) {
    return (
      <div className="empty-state">
        No application records found.
      </div>
    );
  }

  return (
    <div className="table-card">
      <div className="table-heading">
        <h2>Recent applications</h2>
        <span>{applications.length} records</span>
      </div>

      <table>
        <thead>
          <tr>
            <th>Application</th>
            <th>Applicant</th>
            <th>Status</th>
          </tr>
        </thead>

        <tbody>
          {applications.map((app) => (
            <tr key={app.id}>
              <td className="table-primary">
                {app.application_number}
              </td>

              <td>{app.applicant_name}</td>

              <td>
                <span
                  className={`status-pill ${String(app.status)
                    .toLowerCase()
                    .replace(/\s+/g, "-")}`}
                >
                  {app.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function App() {
  const [workspace, setWorkspace] = useState(readWorkspace);
  const [searchQuery, setSearchQuery] = useState("");
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);
  const [loadingConversationId, setLoadingConversationId] = useState(null);
  const [chatError, setChatError] = useState("");

  const {
    conversations,
    activeConversationId,
    activeView,
    sidebarCollapsed,
  } = workspace;

  const updateWorkspace = useCallback((updater) => {
    setWorkspace((current) =>
      typeof updater === "function" ? updater(current) : updater
    );
  }, []);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(workspace));
  }, [workspace]);

  const activeConversation = useMemo(
    () =>
      conversations.find(
        (chat) => chat.id === activeConversationId
      ) || null,
    [conversations, activeConversationId]
  );

  useEffect(() => {
    if (!activeConversationId) return;

    let cancelled = false;

    async function loadConversationMessages() {
      try {
        const response = await fetch(
          `${API_BASE}/api/chat/conversations/${activeConversationId}`
        );

        if (!response.ok) {
          throw new Error("Unable to load conversation messages.");
        }

        const data = await response.json();

        if (cancelled) return;

        const messages = (data.messages || []).map((message) => ({
          id: crypto.randomUUID(),
          role: message.role,
          content: message.content,
          createdAt: new Date().toISOString(),
        }));

        updateWorkspace((current) => ({
          ...current,
          conversations: current.conversations.map((chat) =>
            chat.id === activeConversationId
              ? {
                ...chat,
                title: data.title,
                messages,
                createdAt: data.created_at,
                updatedAt: data.updated_at,
              }
              : chat
          ),
        }));
      } catch (error) {
        if (!cancelled) {
          console.error("Message loading error:", error);
        }
      }
    }

    loadConversationMessages();

    return () => {
      cancelled = true;
    };
  }, [activeConversationId, updateWorkspace]);

  useEffect(() => {
    let cancelled = false;

    async function loadConversations() {
      try {
        const response = await fetch(
          `${API_BASE}/api/chat/conversations`
        );

        if (!response.ok) {
          throw new Error("Unable to load conversations.");
        }

        const data = await response.json();

        if (cancelled) return;

        updateWorkspace((current) => {
          const existingConversations = current.conversations;

          const serverConversations = (
            data.conversations || []
          ).map((conversation) => {
            const existing = existingConversations.find(
              (chat) => chat.id === conversation.id
            );

            return {
              id: conversation.id,
              title: conversation.title,
              createdAt: conversation.created_at,
              updatedAt: conversation.updated_at,
              messages: existing?.messages || [],
            };
          });

          const activeExists = serverConversations.some(
            (chat) => chat.id === current.activeConversationId
          );

          return {
            ...current,
            conversations: serverConversations,
            activeConversationId: activeExists
              ? current.activeConversationId
              : serverConversations[0]?.id || null,
          };
        });
      } catch (error) {
        console.error("Conversation loading error:", error);
      }
    }

    loadConversations();

    return () => {
      cancelled = true;
    };
  }, [updateWorkspace]);

  const createNewChat = useCallback(async () => {
    const conversation = createConversation();

    setChatError("");

    try {
      const response = await fetch(
        `${API_BASE}/api/chat/conversations/${conversation.id}`,
        {
          method: "POST",
        }
      );

      if (!response.ok) {
        throw new Error("Unable to create a new conversation.");
      }

      const data = await response.json();

      const newConversation = {
        ...conversation,
        id: data.id,
        title: data.title,
        createdAt: data.created_at,
        updatedAt: data.updated_at,
      };

      updateWorkspace((current) => ({
        ...current,
        conversations: [
          newConversation,
          ...current.conversations,
        ],
        activeConversationId: newConversation.id,
        activeView: "chat",
      }));

      setIsMobileSidebarOpen(false);
    } catch (error) {
      setChatError(error.message || "Unable to create a new chat.");
    }
  }, [updateWorkspace]);

  useEffect(() => {
    const handleShortcut = (event) => {
      if (
        (event.metaKey || event.ctrlKey) &&
        event.key.toLowerCase() === "k"
      ) {
        event.preventDefault();
        createNewChat();
      }
    };

    window.addEventListener("keydown", handleShortcut);

    return () => {
      window.removeEventListener("keydown", handleShortcut);
    };
  }, [createNewChat]);

  const selectView = (view) => {
    updateWorkspace((current) => ({
      ...current,
      activeView: view,
    }));

    setIsMobileSidebarOpen(false);
  };

  const selectConversation = (id) => {
    updateWorkspace((current) => ({
      ...current,
      activeConversationId: id,
      activeView: "chat",
    }));

    setChatError("");
    setIsMobileSidebarOpen(false);
  };


  const renameConversation = async (id, title) => {
    const nextTitle = title.trim();

    if (!nextTitle) return;

    if (nextTitle.length > 200) {
      setChatError("Conversation title cannot exceed 200 characters.");
      return;
    }

    setChatError("");

    try {
      const response = await fetch(
        `${API_BASE}/api/chat/conversations/${id}?title=${encodeURIComponent(nextTitle)}`,
        {
          method: "PATCH",
        }
      );

      if (!response.ok) {
        let detail = "Unable to rename conversation.";

        try {
          const data = await response.json();
          detail = data.detail || detail;
        } catch {
          // Response was not JSON.
        }

        throw new Error(detail);
      }

      const data = await response.json();

      updateWorkspace((current) => ({
        ...current,
        conversations: current.conversations.map((chat) =>
          chat.id === id
            ? {
              ...chat,
              title: data.title,
              updatedAt: data.updated_at,
            }
            : chat
        ),
      }));
    } catch (error) {
      setChatError(
        error.message || "Unable to rename conversation."
      );
    }
  };


  const deleteConversation = async (id) => {
    setChatError("");

    try {
      const response = await fetch(
        `${API_BASE}/api/chat/conversations/${id}`,
        {
          method: "DELETE",
        }
      );

      if (!response.ok) {
        let detail = "Unable to delete conversation.";

        try {
          const data = await response.json();
          detail = data.detail || detail;
        } catch {
          // Response was not JSON.
        }

        throw new Error(detail);
      }

      updateWorkspace((current) => {
        const remaining = current.conversations.filter(
          (chat) => chat.id !== id
        );

        const wasActive = current.activeConversationId === id;

        const nextActive = wasActive
          ? remaining[0]?.id ?? null
          : current.activeConversationId;

        return {
          ...current,
          conversations: remaining,
          activeConversationId: nextActive,
          activeView: wasActive ? "chat" : current.activeView,
        };
      });
    } catch (error) {
      setChatError(
        error.message || "Unable to delete conversation."
      );
    }
  };

  const toggleSidebar = () =>
    updateWorkspace((current) => ({
      ...current,
      sidebarCollapsed: !current.sidebarCollapsed,
    }));

  const sendMessage = async (prompt) => {
    const question = prompt.trim();

    if (!question || loadingConversationId) return;

    let conversationId = activeConversationId;

    if (!conversationId) {
      const newConversation = createConversation();
      conversationId = newConversation.id;

      updateWorkspace((current) => ({
        ...current,
        conversations: [
          newConversation,
          ...current.conversations,
        ],
        activeConversationId: conversationId,
        activeView: "chat",
      }));
    }

    const now = new Date().toISOString();

    const userMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: question,
      createdAt: now,
    };

    updateWorkspace((current) => ({
      ...current,
      activeView: "chat",
      conversations: current.conversations.map((chat) =>
        chat.id === conversationId
          ? {
            ...chat,
            title:
              chat.messages.length === 0 && chat.title === "New chat"
                ? makeTitle(question)
                : chat.title,
            messages: [...chat.messages, userMessage],
            updatedAt: now,
          }
          : chat
      ),
    }));

    setLoadingConversationId(conversationId);
    setChatError("");

    try {
      const response = await fetch(`${API_BASE}/api/chat/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          conversation_id: conversationId,
          question,
          history: (() => {
            const conversation = conversations.find(
              (chat) => chat.id === conversationId
            );

            return (conversation?.messages || [])
              .slice(-20)
              .map((message) => ({
                role: message.role,
                content: message.content,
              }));
          })(),
        }),
      });

      if (!response.ok) {
        let detail = `Chat request failed (${response.status}).`;

        try {
          const body = await response.json();
          detail = body.detail || detail;
        } catch {
          // Response was not JSON.
        }

        throw new Error(detail);
      }

      const data = await response.json();

      if (
        typeof data.answer !== "string" ||
        !data.answer.trim()
      ) {
        throw new Error("The chatbot returned an empty answer.");
      }

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        createdAt: new Date().toISOString(),
      };

      updateWorkspace((current) => ({
        ...current,
        conversations: current.conversations.map((chat) =>
          chat.id === conversationId
            ? {
              ...chat,
              messages: [...chat.messages, assistantMessage],
              updatedAt: assistantMessage.createdAt,
            }
            : chat
        ),
      }));
    } catch (error) {
      setChatError(
        error.message || "Unable to contact the chatbot."
      );
    } finally {
      setLoadingConversationId(null);
    }
  };

  return (
    <div
      className={`app-layout ${sidebarCollapsed ? "sidebar-collapsed" : ""
        }`}
    >
      {isMobileSidebarOpen && (
        <button
          className="mobile-scrim"
          aria-label="Close navigation"
          onClick={() => setIsMobileSidebarOpen(false)}
        />
      )}

      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        activeView={activeView}
        collapsed={sidebarCollapsed}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        onNewChat={createNewChat}
        onSelectConversation={selectConversation}
        onSelectView={selectView}
        onToggleCollapse={toggleSidebar}
        onRenameConversation={renameConversation}
        onDeleteConversation={deleteConversation}
        mobileOpen={isMobileSidebarOpen}
        onCloseMobile={() => setIsMobileSidebarOpen(false)}
      />

      <main className="main-workspace">
        <button
          className="mobile-menu-button"
          onClick={() => setIsMobileSidebarOpen(true)}
          aria-label="Open navigation"
        >
          <span>☰</span>
        </button>

        {activeView === "chat" ? (
          <ChatWelcome
            conversation={activeConversation}
            loading={
              loadingConversationId === activeConversationId
            }
            error={chatError}
            onSend={sendMessage}
            onNewChat={createNewChat}
          />
        ) : (
          <WorkspaceView view={activeView} />
        )}
      </main>
    </div>
  );
}

export default App;
