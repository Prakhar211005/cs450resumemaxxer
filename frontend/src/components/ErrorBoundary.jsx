import { Component } from "react";

/**
 * Catches a rendering crash so the student sees a plain message instead of a
 * blank page or a stack trace (W5). Layout gives it a new `key` on every
 * route change, so moving to another page clears the error.
 */
export default class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error, info) {
    // Kept in the console for whoever is debugging; never shown on the page.
    console.warn("Page crashed:", error, info?.componentStack);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <section className="narrow center">
        <div className="status-icon error" aria-hidden>!</div>
        <h1>This page hit a problem</h1>
        <p>Your history and saved job descriptions are safe. Reload the page, or go back to the start.</p>
        <div className="actions">
          <button type="button" className="button primary" onClick={() => window.location.reload()}>Reload the page</button>
          <a href="/" className="button">Go to the welcome page</a>
        </div>
      </section>
    );
  }
}
