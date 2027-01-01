import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '../pages/LandingPage';
import { StatusBadge } from '../components/UI';

describe('SentinelRoad AI Frontend', () => {
  it('renders LandingPage hero and human verification messaging', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>,
    );
    expect(screen.getByText(/Real-Time Road Accident Detection/i)).toBeInTheDocument();
    expect(screen.getByText(/Mandatory Human Verification/i)).toBeInTheDocument();
  });

  it('renders formatted incident status badge', () => {
    render(<StatusBadge value="PENDING_VERIFICATION" />);
    expect(screen.getByText('PENDING VERIFICATION')).toBeInTheDocument();
  });
});
