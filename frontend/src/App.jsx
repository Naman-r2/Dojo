import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './auth';
import Layout from './components/Layout';
import { PageLoader } from './components/ui';
import { LoginPage, RegisterPage } from './pages/Auth';
import ChallengePage from './pages/Challenge';
import DashboardPage from './pages/Dashboard';
import GroupPage from './pages/Group';
import ProfilePage from './pages/Profile';
import SubmissionsPage from './pages/Submissions';

export default function App() {
  const { user, ready } = useAuth();
  if (!ready) return <PageLoader />;

  if (!user) {
    return (
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
        <Route path="*" element={<LoginPage />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="groups/:groupId" element={<GroupPage />} />
        <Route path="challenges/:challengeId" element={<ChallengePage />} />
        <Route path="submissions" element={<SubmissionsPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
