import { Navigate, Route, Routes } from "react-router-dom";
import { Nav } from "./components/Nav";
import { TemplatesPage } from "./pages/TemplatesPage";
import { ProvidersPage } from "./pages/ProvidersPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { ProjectDetailPage } from "./pages/ProjectDetailPage";
import { ReviewPage } from "./pages/ReviewPage";

function App() {
  return (
    <>
      <Nav />
      <main>
        <Routes>
          <Route path="/" element={<Navigate to="/projects" replace />} />
          <Route path="/templates" element={<TemplatesPage />} />
          <Route path="/providers" element={<ProvidersPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/projects" element={<ProjectsPage />} />
          <Route path="/projects/:projectId" element={<ProjectDetailPage />} />
          <Route path="/review/:runId" element={<ReviewPage />} />
        </Routes>
      </main>
    </>
  );
}

export default App;
