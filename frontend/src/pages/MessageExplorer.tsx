import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';

export function MessageExplorer() {
  const [searchParams] = useSearchParams();
  const [topic, setTopic] = useState(searchParams.get('topic') ?? '');
  const [partition, setPartition] = useState(Number(searchParams.get('partition') ?? 0));
  const [offset, setOffset] = useState(0);
  const [produceValue, setProduceValue] = useState('');
  const queryClient = useQueryClient();

  const { data: topics = [] } = useQuery({ queryKey: ['topics'], queryFn: api.listTopics });

  const { data: consumeResult } = useQuery({
    queryKey: ['consume', topic, partition, offset],
    queryFn: () => api.consume(topic, partition, offset),
    enabled: Boolean(topic),
  });

  const produceMutation = useMutation({
    mutationFn: () => api.produce(topic, partition, produceValue),
    onSuccess: () => {
      setProduceValue('');
      queryClient.invalidateQueries({ queryKey: ['consume', topic, partition] });
    },
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Message Explorer</h1>

      <div className="flex flex-wrap items-end gap-3 rounded-xl border border-border bg-card p-4">
        <label className="text-sm">
          <span className="block text-xs text-text-secondary mb-1">Topic</span>
          <select
            value={topic}
            onChange={(e) => {
              setTopic(e.target.value);
              setOffset(0);
            }}
            className="px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none"
          >
            <option value="">Select a topic</option>
            {topics.map((t) => (
              <option key={t.name} value={t.name}>
                {t.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          <span className="block text-xs text-text-secondary mb-1">Partition</span>
          <input
            type="number"
            min={0}
            value={partition}
            onChange={(e) => setPartition(Number(e.target.value))}
            className="w-24 px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none"
          />
        </label>
        <label className="text-sm">
          <span className="block text-xs text-text-secondary mb-1">Offset</span>
          <input
            type="number"
            min={0}
            value={offset}
            onChange={(e) => setOffset(Number(e.target.value))}
            className="w-24 px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none"
          />
        </label>
        {consumeResult && (
          <span className="text-xs text-text-secondary pb-2">
            high water mark: {consumeResult.high_water_mark}
          </span>
        )}
      </div>

      {topic && (
        <div className="flex items-center gap-2 rounded-xl border border-border bg-card p-4">
          <input
            value={produceValue}
            onChange={(e) => setProduceValue(e.target.value)}
            placeholder="Message payload"
            className="flex-1 px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
          />
          <button
            disabled={!produceValue || produceMutation.isPending}
            onClick={() => produceMutation.mutate()}
            className="px-3 py-1.5 rounded-lg text-sm font-medium bg-accent text-white disabled:opacity-50 hover:opacity-90 transition-opacity duration-150"
          >
            Produce
          </button>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card overflow-hidden">
        <table className="w-full text-sm font-mono">
          <thead className="bg-bg-secondary text-text-secondary text-xs uppercase tracking-wide font-sans">
            <tr>
              <th className="text-left px-4 py-2.5 font-medium">Offset</th>
              <th className="text-left px-4 py-2.5 font-medium">Timestamp</th>
              <th className="text-left px-4 py-2.5 font-medium">Key</th>
              <th className="text-left px-4 py-2.5 font-medium">Value</th>
            </tr>
          </thead>
          <tbody>
            {consumeResult?.records.map((r) => (
              <tr key={r.offset} className="border-t border-border hover:bg-hover transition-colors duration-150">
                <td className="px-4 py-2 text-text-secondary">{r.offset}</td>
                <td className="px-4 py-2 text-text-secondary">{new Date(r.timestamp_ms).toLocaleTimeString()}</td>
                <td className="px-4 py-2">{r.key ?? '—'}</td>
                <td className="px-4 py-2 whitespace-pre-wrap break-all">{r.value}</td>
              </tr>
            ))}
            {(!consumeResult || consumeResult.records.length === 0) && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-text-secondary font-sans">
                  {topic ? 'No messages at this offset.' : 'Select a topic to browse messages.'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
