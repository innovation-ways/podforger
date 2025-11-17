import React from 'react';
import { ReferenceArrayInput, SelectArrayInput } from 'react-admin';

interface RSSSourceSelectorProps {
  source: string;
  label: string;
  helperText?: string;
}

/**
 * RSS source multi-selector component
 */
export const RSSSourceSelector: React.FC<RSSSourceSelectorProps> = ({
  source,
  label,
  helperText,
}) => {
  return (
    <ReferenceArrayInput
      source={source}
      reference="rss-sources"
      label={label}
    >
      <SelectArrayInput
        optionText={(record) => `${record.name} (${record.feedUrl})`}
        helperText={helperText}
        fullWidth
      />
    </ReferenceArrayInput>
  );
};
