import { expect, jest, test } from '@jest/globals';
import { act } from 'react';
import ReactDOMClient from 'react-dom/client';

/** Run 0382ccf826ff43ce85afb7aa2f534530, TASK-002, AC-003: mount the real entry. */
test('the React entry renders UI into the page root', async () => {
  const container = document.createElement('div');
  container.id = 'root';
  document.body.append(container);

  const createRoot = jest.spyOn(ReactDOMClient, 'createRoot');
  const previousActEnvironment = globalThis.IS_REACT_ACT_ENVIRONMENT;
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;

  try {
    await act(async () => {
      require('./main.jsx');
    });

    expect(createRoot).toHaveBeenCalledWith(container);
    expect(container.childElementCount).toBeGreaterThan(0);
  } finally {
    try {
      await act(async () => {
        createRoot.mock.results[0]?.value?.unmount();
      });
    } finally {
      createRoot.mockRestore();
      globalThis.IS_REACT_ACT_ENVIRONMENT = previousActEnvironment;
      container.remove();
    }
  }
});
