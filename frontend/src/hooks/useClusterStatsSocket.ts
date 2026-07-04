import { useEffect, useRef, useState } from 'react';

export interface ClusterStatsPoint {
  time: string;
  active_brokers: number;
  topics: number;
  partitions: number;
  message_count: number;
}

const MAX_POINTS = 30;

/** Subscribes to the broker's live WebSocket feed and keeps a rolling window
 * of samples so the dashboard can chart publish-rate style series without
 * polling REST endpoints on a timer. */
export function useClusterStatsSocket() {
  const [history, setHistory] = useState<ClusterStatsPoint[]>([]);
  const [connected, setConnected] = useState(false);
  const lastCount = useRef<number | null>(null);

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const socket = new WebSocket(`${protocol}://${window.location.host}/ws/cluster-stats`);

    socket.onopen = () => setConnected(true);
    socket.onclose = () => setConnected(false);
    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      const point: ClusterStatsPoint = {
        time: new Date().toLocaleTimeString(),
        active_brokers: data.active_brokers,
        topics: data.topics,
        partitions: data.partitions,
        message_count: data.message_count,
      };
      lastCount.current = data.message_count;
      setHistory((prev) => [...prev.slice(-(MAX_POINTS - 1)), point]);
    };

    return () => socket.close();
  }, []);

  return { history, connected };
}
