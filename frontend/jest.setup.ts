// Extends expect() with jest-dom matchers (toBeInTheDocument, etc.).
import '@testing-library/jest-dom';

// jsdom lacks ResizeObserver, which recharts' ResponsiveContainer relies on.
// A no-op stub keeps chart components from throwing during render tests.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
// eslint-disable-next-line @typescript-eslint/no-explicit-any
(global as any).ResizeObserver = ResizeObserverStub;
