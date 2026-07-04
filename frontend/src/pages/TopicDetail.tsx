import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { api } from '../api/client';

export function TopicDetail() {
  const { topicName = '' } = useParams();
  const { data: topic } = useQuery({
    queryKey: ['topic', topicName],
    queryFn: () => api.getTopic(topicName),
  });

  if (!topic) return null;

  return (
    <div className="space-y-4">
      <Link to="/topics" className="flex items-center gap-1.5 text-sm text-text-secondary hover:text-text w-fit">
        <ArrowLeft size={15} /> Back to Topics
      </Link>
      <h1 className="text-xl font-semibold">{topic.name}</h1>

      <div className="rounded-xl border border-border bg-card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-bg-secondary text-text-secondary text-xs uppercase tracking-wide">
            <tr>
              <th className="text-left px-4 py-2.5 font-medium">Partition</th>
              <th className="text-left px-4 py-2.5 font-medium">Leader</th>
              <th className="text-left px-4 py-2.5 font-medium">Replicas</th>
              <th className="text-left px-4 py-2.5 font-medium">ISR</th>
              <th className="text-left px-4 py-2.5 font-medium">High Water Mark</th>
              <th className="px-4 py-2.5" />
            </tr>
          </thead>
          <tbody>
            {topic.partitions.map((p) => (
              <tr key={p.partition_id} className="border-t border-border hover:bg-hover transition-colors duration-150">
                <td className="px-4 py-2.5 font-medium">{p.partition_id}</td>
                <td className="px-4 py-2.5">Broker {p.leader}</td>
                <td className="px-4 py-2.5 text-text-secondary">{p.replicas.join(', ')}</td>
                <td className="px-4 py-2.5 text-text-secondary">{p.isr.join(', ')}</td>
                <td className="px-4 py-2.5 tabular-nums">{p.high_water_mark}</td>
                <td className="px-4 py-2.5 text-right">
                  <Link
                    to={`/messages?topic=${topic.name}&partition=${p.partition_id}`}
                    className="text-accent text-sm hover:underline"
                  >
                    View messages
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
