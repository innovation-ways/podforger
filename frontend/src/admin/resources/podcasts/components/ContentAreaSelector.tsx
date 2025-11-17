import React from 'react';
import { ReferenceArrayInput, SelectArrayInput } from 'react-admin';

interface ContentAreaSelectorProps {
  source: string;
  label: string;
  helperText?: string;
}

/**
 * Content area multi-selector component
 */
export const ContentAreaSelector: React.FC<ContentAreaSelectorProps> = ({
  source,
  label,
  helperText,
}) => {
  return (
    <ReferenceArrayInput
      source={source}
      reference="content-areas"
      label={label}
    >
      <SelectArrayInput
        optionText="name"
        helperText={helperText}
        fullWidth
      />
    </ReferenceArrayInput>
  );
};
