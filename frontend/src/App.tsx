import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Dashboard } from './pages/Dashboard';
import { Topics } from './pages/Topics';
import { TopicDetail } from './pages/TopicDetail';
import { Brokers } from './pages/Brokers';
import { ConsumerGroups } from './pages/ConsumerGroups';
import { MessageExplorer } from './pages/MessageExplorer';
import { Placeholder } from './pages/Placeholder';

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="brokers" element={<Brokers />} />
            <Route path="topics" element={<Topics />} />
            <Route path="topics/:topicName" element={<TopicDetail />} />
            <Route path="replication" element={<Placeholder title="Replication" />} />
            <Route path="consumer-groups" element={<ConsumerGroups />} />
            <Route path="messages" element={<MessageExplorer />} />
            <Route path="metrics" element={<Placeholder title="Metrics" />} />
            <Route path="logs" element={<Placeholder title="Logs" />} />
            <Route path="settings" element={<Placeholder title="Settings" />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
