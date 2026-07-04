import type {
  BrokerView,
  ConsumeResponse,
  ConsumerGroupView,
  DashboardSummary,
  TopicView,
} from './types';

const BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = localStorage.getItem('eh_token');
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...options,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  listTopics: () => request<TopicView[]>('/topics'),
  getTopic: (name: string) => request<TopicView>(`/topics/${encodeURIComponent(name)}`),
  createTopic: (payload: {
    name: string;
    num_partitions: number;
    replication_factor: number;
    retention_ms: number;
  }) => request<TopicView>('/topics', { method: 'POST', body: JSON.stringify(payload) }),
  deleteTopic: (name: string) =>
    request<void>(`/topics/${encodeURIComponent(name)}`, { method: 'DELETE' }),

  produce: (topic: string, partition: number, value: string, key?: string) =>
    request<{ partition: number; offset: number }>(
      `/topics/${encodeURIComponent(topic)}/partitions/${partition}/produce`,
      { method: 'POST', body: JSON.stringify({ value, key: key ?? null }) },
    ),

  consume: (topic: string, partition: number, offset: number, maxRecords = 100) =>
    request<ConsumeResponse>(
      `/topics/${encodeURIComponent(topic)}/partitions/${partition}/consume?offset=${offset}&max_records=${maxRecords}`,
    ),

  listBrokers: () => request<BrokerView[]>('/brokers'),

  listConsumerGroups: () => request<ConsumerGroupView[]>('/consumer-groups'),

  dashboardSummary: () => request<DashboardSummary>('/dashboard/summary'),

  clusterController: () =>
    request<{
      controller_id: number | null;
      nodes: { node_id: number; state: string; term: number; is_controller: boolean }[];
    }>('/cluster/controller'),
};
