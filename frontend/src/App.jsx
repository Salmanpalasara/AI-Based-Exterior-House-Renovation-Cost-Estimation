import { Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import DashboardPage from './pages/DashboardPage'
import CreateProjectPage from './pages/CreateProjectPage'
import RegionsPage from './pages/RegionsPage'
import MaterialsPage from './pages/MaterialsPage'
import PreviewPage from './pages/PreviewPage'
import EstimationPage from './pages/EstimationPage'
import ReportPage from './pages/ReportPage'
import CataloguePage from './pages/CataloguePage'
import CalculatorPage from './pages/CalculatorPage'

export default function App() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Navbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/projects/new" element={<CreateProjectPage />} />
          <Route path="/projects/:projectId/upload" element={<CreateProjectPage />} />
          <Route path="/projects/:projectId/regions" element={<RegionsPage />} />
          <Route path="/projects/:projectId/materials" element={<MaterialsPage />} />
          <Route path="/projects/:projectId/preview" element={<PreviewPage />} />
          <Route path="/projects/:projectId/estimate" element={<EstimationPage />} />
          <Route path="/projects/:projectId/report" element={<ReportPage />} />
          <Route path="/catalogue" element={<CataloguePage />} />
          <Route path="/calculator" element={<CalculatorPage />} />
        </Routes>
      </main>
      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        AI-Based Exterior House Renovation &amp; Cost Estimation System — Advisory planning tool. Sample rates and single-image estimates should be verified prior to construction.
      </footer>
    </div>
  )
}
