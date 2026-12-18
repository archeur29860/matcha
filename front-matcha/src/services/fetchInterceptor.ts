const originalFetch = window.fetch.bind(window);

window.fetch = async (...args) => {
  const response = await originalFetch(...args);

  if (response.status === 401) {
    localStorage.removeItem('token');

    if (window.location.pathname !== '/login') {
      window.location.href = '/login';
    }
  }

  return response;
};