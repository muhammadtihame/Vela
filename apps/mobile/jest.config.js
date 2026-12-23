module.exports = {
  preset: "ts-jest",
  testEnvironment: "node",
  roots: ["<rootDir>/src/__tests__"],
  testPathIgnorePatterns: ["/node_modules/", "/__mocks__/"],
  moduleNameMapper: {
    "^@vela/shared-types$": "<rootDir>/../../packages/shared-types/src",
    "^react-native$": "<rootDir>/src/__tests__/__mocks__/react-native.ts"
  },
  transform: {
    "^.+\\.tsx?$": ["ts-jest", { tsconfig: "<rootDir>/tsconfig.json" }]
  }
};
