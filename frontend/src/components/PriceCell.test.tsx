import { render, screen } from '@testing-library/react';
import { PriceCell } from './PriceCell';

describe('PriceCell', () => {
  it('renders a formatted price', () => {
    render(<PriceCell price={190.5} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveTextContent('190.50');
  });

  it('renders an em-dash for null price', () => {
    render(<PriceCell price={null} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveTextContent('—');
  });

  it('flashes up when the price increases', () => {
    const { rerender } = render(<PriceCell price={100} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveAttribute('data-flash', 'none');

    rerender(<PriceCell price={101} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveAttribute('data-flash', 'up');
    expect(screen.getByTestId('pc').className).toContain('animate-flash-up');
  });

  it('flashes down when the price decreases', () => {
    const { rerender } = render(<PriceCell price={100} testId="pc" />);
    rerender(<PriceCell price={99} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveAttribute('data-flash', 'down');
    expect(screen.getByTestId('pc').className).toContain('animate-flash-down');
  });

  it('does not flash when the price is unchanged', () => {
    const { rerender } = render(<PriceCell price={100} testId="pc" />);
    rerender(<PriceCell price={100} testId="pc" />);
    expect(screen.getByTestId('pc')).toHaveAttribute('data-flash', 'none');
  });
});
