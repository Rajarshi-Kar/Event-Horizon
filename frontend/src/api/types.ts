export interface PartitionView {
  partition_id: number;
  leader: number;
  replicas: number[];
  isr: number[];
  high_water_mark: number;
}

export interface TopicView {
  name: string;
  replication_factor: number;
  retention_ms: number;
  partitions: PartitionView[];
}

export interface RecordView {
  offset: number;
  timestamp_ms: number;
  key: string | null;
  value: string;
}

export interface ConsumeResponse {
  records: RecordView[];
  next_offset: number;
  high_water_mark: number;
}

export interface BrokerView {
  broker_id: number;
  host: string;
  port: number;
  alive: boolean;
  started_at_ms: number;
}

export interface ConsumerGroupView {
  group_id: string;
  topic: string;
  generation_id: number;
  members: string[];
  assignment: Record<string, number[]>;
  lag_by_partition: Record<string, number>;
}

export interface DashboardSummary {
  active_brokers: number;
  total_brokers: number;
  topics: number;
  partitions: number;
  message_count: number;
  consumer_lag: number;
}
