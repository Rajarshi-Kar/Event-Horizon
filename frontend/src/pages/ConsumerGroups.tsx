import { useQuery } from '@tanstack/react-query';
import { api } from '../api/client';

export function ConsumerGroups() {
  const { data: groups = [] } = useQuery({
    queryKey: ['consumer-groups'],
    queryFn: api.listConsumerGroups,
    refetchInterval: 3000,
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Consumer Groups</h1>
      <div className="space-y-3">
        {groups.map((group) => (
          <div key={group.group_id} className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-center justify-between mb-3">
              <div>
                <span className="font-medium text-sm">{group.group_id}</span>
                <span className="text-text-secondary text-sm ml-2">on {group.topic}</span>
              </div>
              <span className="text-xs text-text-secondary">Generation {group.generation_id}</span>
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div>
                <div className="text-xs text-text-secondary mb-1">Members</div>
                {group.members.map((m) => (
                  <div key={m} className="flex items-center justify-between py-1">
                    <span>{m}</span>
                    <span className="text-text-secondary text-xs">
                      partitions {group.assignment[m]?.join(', ') || '—'}
                    </span>
                  </div>
                ))}
              </div>
              <div>
                <div className="text-xs text-text-secondary mb-1">Lag by partition</div>
                {Object.entries(group.lag_by_partition).map(([pid, lag]) => (
                  <div key={pid} className="flex items-center justify-between py-1">
                    <span>Partition {pid}</span>
                    <span className={lag > 0 ? 'text-warning' : 'text-success'}>{lag}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
        {groups.length === 0 && (
          <div className="rounded-xl border border-border bg-card p-8 text-center text-text-secondary text-sm">
            No consumer groups have joined yet.
          </div>
        )}
      </div>
    </div>
  );
}
