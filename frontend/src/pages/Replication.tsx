import { useQuery } from '@tanstack/react-query';
import { Crown, GitBranch } from 'lucide-react';
import { api } from '../api/client';

export function Replication() {
  const { data } = useQuery({
    queryKey: ['cluster-controller'],
    queryFn: api.clusterController,
    refetchInterval: 2000,
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Replication &amp; Consensus</h1>
        <p className="text-sm text-text-secondary mt-1">
          The cluster controller is elected via a Raft consensus module and is responsible for
          recording partition-leader reassignments when a broker fails.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {data?.nodes.map((node) => (
          <div key={node.node_id} className="rounded-xl border border-border bg-card p-4 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <GitBranch size={16} className="text-text-secondary" />
                <span className="font-medium text-sm">Node {node.node_id}</span>
              </div>
              {node.is_controller && <Crown size={15} className="text-warning" />}
            </div>
            <div className="text-xs text-text-secondary space-y-1">
              <div>
                Raft state:{' '}
                <span className="font-medium text-text">{node.state.toLowerCase()}</span>
              </div>
              <div>Term: {node.term}</div>
            </div>
          </div>
        ))}
        {!data && (
          <div className="col-span-3 rounded-xl border border-border bg-card p-8 text-center text-text-secondary text-sm">
            Loading Raft cluster state...
          </div>
        )}
      </div>
    </div>
  );
}
