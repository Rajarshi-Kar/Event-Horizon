import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { Plus, Trash2, Search, Lock } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../auth/AuthContext';

export function Topics() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { token } = useAuth();
  const [search, setSearch] = useState('');
  const [showCreate, setShowCreate] = useState(false);

  const { data: topics = [] } = useQuery({ queryKey: ['topics'], queryFn: api.listTopics });

  const createMutation = useMutation({
    mutationFn: api.createTopic,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['topics'] });
      setShowCreate(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteTopic,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['topics'] }),
  });

  const filtered = topics.filter((t) => t.name.toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Topics</h1>
        <button
          onClick={() => (token ? setShowCreate(true) : navigate('/login'))}
          className="flex items-center gap-1.5 bg-accent text-white text-sm font-medium px-3 py-2 rounded-lg hover:opacity-90 transition-opacity duration-150"
        >
          {token ? <Plus size={15} /> : <Lock size={15} />} Create Topic
        </button>
      </div>

      <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-card border border-border w-80">
        <Search size={15} className="text-text-secondary" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search topics..."
          className="bg-transparent outline-none text-sm flex-1"
        />
      </div>

      <div className="rounded-xl border border-border bg-card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-bg-secondary text-text-secondary text-xs uppercase tracking-wide">
            <tr>
              <th className="text-left px-4 py-2.5 font-medium">Topic</th>
              <th className="text-left px-4 py-2.5 font-medium">Partitions</th>
              <th className="text-left px-4 py-2.5 font-medium">Replication</th>
              <th className="text-left px-4 py-2.5 font-medium">Messages</th>
              <th className="text-left px-4 py-2.5 font-medium">Retention</th>
              <th className="px-4 py-2.5" />
            </tr>
          </thead>
          <tbody>
            {filtered.map((topic) => {
              const messages = topic.partitions.reduce((sum, p) => sum + p.high_water_mark, 0);
              return (
                <tr key={topic.name} className="border-t border-border hover:bg-hover transition-colors duration-150">
                  <td className="px-4 py-2.5">
                    <Link to={`/topics/${topic.name}`} className="font-medium text-text hover:text-accent">
                      {topic.name}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5">{topic.partitions.length}</td>
                  <td className="px-4 py-2.5">{topic.replication_factor}</td>
                  <td className="px-4 py-2.5 tabular-nums">{messages}</td>
                  <td className="px-4 py-2.5 text-text-secondary">
                    {Math.round(topic.retention_ms / (60 * 60 * 1000))}h
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <button
                      onClick={() => (token ? deleteMutation.mutate(topic.name) : navigate('/login'))}
                      className="text-text-secondary hover:text-danger transition-colors duration-150"
                    >
                      <Trash2 size={15} />
                    </button>
                  </td>
                </tr>
              );
            })}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-text-secondary text-sm">
                  No topics yet. Create one to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {showCreate && (
        <CreateTopicModal
          onClose={() => setShowCreate(false)}
          onSubmit={(payload) => createMutation.mutate(payload)}
          submitting={createMutation.isPending}
        />
      )}
    </div>
  );
}

function CreateTopicModal({
  onClose,
  onSubmit,
  submitting,
}: {
  onClose: () => void;
  onSubmit: (payload: {
    name: string;
    num_partitions: number;
    replication_factor: number;
    retention_ms: number;
  }) => void;
  submitting: boolean;
}) {
  const [name, setName] = useState('');
  const [partitions, setPartitions] = useState(3);
  const [replicationFactor, setReplicationFactor] = useState(1);
  const [retentionHours, setRetentionHours] = useState(168);

  return (
    <div className="fixed inset-0 bg-black/20 flex items-center justify-center z-50">
      <div className="bg-card border border-border rounded-xl p-5 w-96 space-y-4">
        <h2 className="text-base font-semibold">Create Topic</h2>
        <div className="space-y-3">
          <Field label="Name">
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
              placeholder="orders"
            />
          </Field>
          <Field label="Partitions">
            <input
              type="number"
              min={1}
              value={partitions}
              onChange={(e) => setPartitions(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
            />
          </Field>
          <Field label="Replication Factor">
            <input
              type="number"
              min={1}
              value={replicationFactor}
              onChange={(e) => setReplicationFactor(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
            />
          </Field>
          <Field label="Retention (hours)">
            <input
              type="number"
              min={1}
              value={retentionHours}
              onChange={(e) => setRetentionHours(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg border border-border bg-bg text-sm outline-none focus:border-accent"
            />
          </Field>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button
            onClick={onClose}
            className="px-3 py-1.5 rounded-lg text-sm text-text-secondary hover:bg-hover transition-colors duration-150"
          >
            Cancel
          </button>
          <button
            disabled={!name || submitting}
            onClick={() =>
              onSubmit({
                name,
                num_partitions: partitions,
                replication_factor: replicationFactor,
                retention_ms: retentionHours * 60 * 60 * 1000,
              })
            }
            className="px-3 py-1.5 rounded-lg text-sm font-medium bg-accent text-white disabled:opacity-50 hover:opacity-90 transition-opacity duration-150"
          >
            Create
          </button>
        </div>
      </div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="text-xs text-text-secondary mb-1 block">{label}</span>
      {children}
    </label>
  );
}
