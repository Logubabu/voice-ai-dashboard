export interface FeatureFlags {
  paymentEnabled: boolean;
  voicePlaygroundEnabled: boolean;
  knowledgeBaseEnabled: boolean;
  analyticsEnabled: boolean;
  teamManagementEnabled: boolean;
}

export const defaultFeatureFlags: FeatureFlags = {
  paymentEnabled: false,
  voicePlaygroundEnabled: true,
  knowledgeBaseEnabled: true,
  analyticsEnabled: true,
  teamManagementEnabled: true,
};
