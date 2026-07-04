import { useQuery } from '@tanstack/react-query';
import { Server } from 'lucide-react';
import { api } from '../api/client';

export function Brokers() {
  const { data: brokers = [] } = useQuery({
    queryKey: ['brokers'],
    queryFn: api.listBrokers,
    refetchInterval: 3000,
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Brokers</h1>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {brokers.map((broker) => (
          <div key={broker.broker_id} className="rounded-xl border border-border bg-card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Server size={16} className="text-text-secondary" />
                <span className="font-medium text-sm">Broker {broker.broker_id}</span>
              </div>
              <span
                className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                  broker.alive ? 'bg-success/10 text-success' : 'bg-danger/10 text-danger'
                }`}
              >
                {broker.alive ? 'Healthy' : 'Unreachable'}
              </span>
            </div>
            <div className="text-xs text-text-secondary space-y-1">
              <div>
                {broker.host}:{broker.port}
              </div>
              <div>Started {new Date(broker.started_at_ms).toLocaleTimeString()}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
