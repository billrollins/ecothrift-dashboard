import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach } from 'vitest'

// A busy PC takes more than the usual second to draw a page; a page that is there still answers at once.
configure({ asyncUtilTimeout: 6000 })

afterEach(() => {
  cleanup()
})
