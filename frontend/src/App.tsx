import { BrowserRouter, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth/AuthContext";
import { AppShell } from "./components/AppShell";
import { AuthLayout } from "./components/AuthLayout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AdminPage } from "./pages/AdminPage";
import { AssessmentResultsPage } from "./pages/AssessmentResultsPage";
import { AssessmentSessionPage } from "./pages/AssessmentSessionPage";
import { ChatPage } from "./pages/ChatPage";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { FeedbackPage } from "./pages/FeedbackPage";
import { InternshipsPage } from "./pages/InternshipsPage";
import { InternshipDetailPage } from "./pages/InternshipDetailPage";
import { CareerProfilePage } from "./pages/CareerProfilePage";
import { CareerApplicationsPage } from "./pages/CareerApplicationsPage";
import { CoursesPage } from "./pages/CoursesPage";
import { DashboardPage } from "./pages/DashboardPage";
import { HomePage } from "./pages/HomePage";
import { InitialAssessmentPage } from "./pages/InitialAssessmentPage";
import { LearningPage } from "./pages/LearningPage";
import { LessonPage } from "./pages/LessonPage";
import { LoginPage } from "./pages/LoginPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { TopicAssessmentPage } from "./pages/TopicAssessmentPage";
import { TopicAssessmentResultPage } from "./pages/TopicAssessmentResultPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<HomePage />} />
            <Route path="courses" element={<CoursesPage />} />
            <Route element={<ProtectedRoute roles={["student"]} />}>
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="learning" element={<LearningPage />} />
              <Route path="chat" element={<ChatPage />} />
              <Route path="leaderboard" element={<LeaderboardPage />} />
              <Route path="analytics" element={<AnalyticsPage />} />
              <Route path="feedback" element={<FeedbackPage />} />
              <Route path="internships" element={<InternshipsPage />} />
              <Route path="internships/:opportunityId" element={<InternshipDetailPage />} />
              <Route path="career/profile" element={<CareerProfilePage />} />
              <Route path="career/applications" element={<CareerApplicationsPage />} />
              <Route path="learning/lessons/:lessonSlug" element={<LessonPage />} />
              <Route path="learning/assessment-attempts/:attemptId" element={<TopicAssessmentPage />} />
              <Route path="learning/assessment-results/:attemptId" element={<TopicAssessmentResultPage />} />
              <Route path="assessment/initial" element={<InitialAssessmentPage />} />
              <Route path="assessment/sessions/:sessionId" element={<AssessmentSessionPage />} />
              <Route path="assessment/results/:resultId" element={<AssessmentResultsPage />} />
            </Route>
            <Route element={<ProtectedRoute />}>
              <Route path="profile" element={<ProfilePage />} />
            </Route>
            <Route element={<ProtectedRoute roles={["admin"]} />}>
              <Route path="admin" element={<AdminPage />} />
            </Route>
          </Route>
          <Route element={<AuthLayout />}>
            <Route path="login" element={<LoginPage />} />
            <Route path="register" element={<RegisterPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
