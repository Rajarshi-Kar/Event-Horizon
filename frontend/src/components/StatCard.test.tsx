import { render, screen } from '@testing-library/react';
import { Server } from 'lucide-react';
import { describe, expect, it } from 'vitest';
import { StatCard } from './StatCard';

describe('StatCard', () => {
  it('renders the label and value', () => {
    render(<StatCard label="Active Brokers" value={3} icon={Server} />);
    expect(screen.getByText('Active Brokers')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });
});
