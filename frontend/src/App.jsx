import Sidebar from "./components/Sidebar";
import ChatWelcome from "./components/ChatWelcome";
import "./App.css";

function App() {
  return (
    <div className="app-layout">
      <Sidebar />
      <ChatWelcome />
    </div>
  );
}

export default App;