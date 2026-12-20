import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { AboutPage } from "./pages/About";
import { ClusterDetailPage } from "./pages/ClusterDetail";
import { Dashboard } from "./pages/Dashboard";
import { Landing } from "./pages/Landing";
import { ShareCardPage } from "./pages/ShareCard";
import { SubmitReport } from "./pages/SubmitReport";
import { VolunteerQueuePage } from "./pages/VolunteerQueue";

export function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#0B1B3A] text-white">
        <Navbar />
        <main className="pb-12">
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/clusters/:id" element={<ClusterDetailPage />} />
            <Route path="/cards/:id" element={<ShareCardPage />} />
            <Route path="/submit" element={<SubmitReport />} />
            <Route path="/volunteer" element={<VolunteerQueuePage />} />
            <Route path="/about" element={<AboutPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
