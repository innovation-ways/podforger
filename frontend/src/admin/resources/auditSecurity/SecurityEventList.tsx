import React, { useState, useCallback, useEffect } from 'react';
import {
  List,
  Datagrid,
  TextField,
  DateField,
  BooleanField,
  FunctionField,
  SelectInput,
  BooleanInput,
  TextInput,
  TopToolbar,
  ExportButton,
  FilterButton,
  useListContext,
  useRefresh,
  Button as RaButton,
} from 'react-admin';
import {
  Box,
  Chip,
  Typography,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  IconButton,
  Divider,
  Alert,
  AlertTitle,
  Paper,
  Stack,
  Tooltip,
  ToggleButtonGroup,
  ToggleButton,
  useTheme,
  alpha,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import SecurityIcon from '@mui/icons-material/Security';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import ErrorIcon from '@mui/icons-material/Error';
import InfoIcon from '@mui/icons-material/Info';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import AccessTimeIcon from '@mui/icons-material/AccessTime';
import LocationOnIcon from '@mui/icons-material/LocationOn';
import DevicesIcon from '@mui/icons-material/Devices';
import PersonIcon from '@mui/icons-material/Person';
import TipsAndUpdatesIcon from '@mui/icons-material/TipsAndUpdates';
import RefreshIcon from '@mui/icons-material/Refresh';
import { SecurityEvent, SecurityEventType, SecuritySeverity } from './types';

/**
 * Hook to fix horizontal overflow on parent containers
 * Ensures the table scrolls within its container, not the entire page
 */
const useFixLayoutOverflow = () => {
  useEffect(() => {
    const layoutContent = document.querySelector('.RaLayout-content') as HTMLElement;
    const mainContent = document.querySelector('.RaLayout-contentWithSidebar') as HTMLElement;
    const listMain = document.querySelector('.RaList-main') as HTMLElement;
    const paper = listMain?.querySelector('.MuiPaper-root') as HTMLElement;

    if (layoutContent) {
      layoutContent.style.maxWidth = '100%';
      layoutContent.style.overflowX = 'hidden';
    }
    if (mainContent) {
      mainContent.style.maxWidth = '100vw';
      mainContent.style.overflowX = 'hidden';
    }
    if (listMain) {
      listMain.style.maxWidth = '100%';
      listMain.style.overflowX = 'auto';
    }
    if (paper) {
      paper.style.maxWidth = '100%';
    }

    return () => {
      if (layoutContent) {
        layoutContent.style.maxWidth = '';
        layoutContent.style.overflowX = '';
      }
      if (mainContent) {
        mainContent.style.maxWidth = '';
        mainContent.style.overflowX = '';
      }
      if (listMain) {
        listMain.style.maxWidth = '';
        listMain.style.overflowX = '';
      }
      if (paper) {
        paper.style.maxWidth = '';
      }
    };
  }, []);
};

/**
 * Scrollable table wrapper with security-focused styling
 */
const ScrollableTableWrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const theme = useTheme();

  return (
    <Box
      sx={{
        width: '100%',
        overflowX: 'auto',
        overflowY: 'auto',
        maxHeight: 'calc(100vh - 320px)',
        borderRadius: 2,
        border: '1px solid',
        borderColor: 'divider',
        backgroundColor: alpha(theme.palette.background.paper, 0.6),
        backdropFilter: 'blur(8px)',
        '& table': {
          minWidth: 1300,
          borderCollapse: 'separate',
          borderSpacing: 0,
        },
        '& .MuiTableCell-root': {
          padding: '14px 16px',
          whiteSpace: 'nowrap',
          borderBottom: '1px solid',
          borderBottomColor: alpha(theme.palette.divider, 0.5),
          fontSize: '0.875rem',
        },
        '& .MuiTableCell-head': {
          fontWeight: 700,
          backgroundColor: alpha(theme.palette.background.default, 0.95),
          position: 'sticky',
          top: 0,
          zIndex: 2,
          borderBottom: '2px solid',
          borderBottomColor: theme.palette.primary.main,
          textTransform: 'uppercase',
          fontSize: '0.75rem',
          letterSpacing: '0.05em',
          color: theme.palette.text.secondary,
        },
        '& .MuiTableRow-root': {
          transition: 'all 0.15s ease-in-out',
          cursor: 'pointer',
        },
        '& .MuiTableRow-root:hover': {
          backgroundColor: alpha(theme.palette.primary.main, 0.04),
          transform: 'scale(1.001)',
        },
        // Severity row highlights
        '& .MuiTableRow-root.severity-critical': {
          backgroundColor: alpha(theme.palette.error.main, 0.03),
          '&:hover': {
            backgroundColor: alpha(theme.palette.error.main, 0.08),
          },
        },
        '& .MuiTableRow-root.severity-high': {
          backgroundColor: alpha(theme.palette.warning.main, 0.02),
          '&:hover': {
            backgroundColor: alpha(theme.palette.warning.main, 0.06),
          },
        },
        // Monospace columns
        '& .column-id .MuiTableCell-root, & td.column-id': {
          fontFamily: '"JetBrains Mono", "Fira Code", monospace',
          fontSize: '0.8rem',
        },
        '& .column-ipAddress .MuiTableCell-root, & td.column-ipAddress': {
          fontFamily: '"JetBrains Mono", "Fira Code", monospace',
          fontSize: '0.8rem',
        },
        // Custom scrollbar
        '&::-webkit-scrollbar': {
          width: 8,
          height: 8,
        },
        '&::-webkit-scrollbar-track': {
          backgroundColor: alpha(theme.palette.divider, 0.1),
          borderRadius: 4,
        },
        '&::-webkit-scrollbar-thumb': {
          backgroundColor: alpha(theme.palette.primary.main, 0.3),
          borderRadius: 4,
          '&:hover': {
            backgroundColor: alpha(theme.palette.primary.main, 0.5),
          },
        },
      }}
    >
      {children}
    </Box>
  );
};

/**
 * Event type choices for filter
 */
const eventTypeChoices = [
  { id: 'failed_login', name: 'Failed Login' },
  { id: 'unauthorized_access', name: 'Unauthorized Access' },
  { id: 'suspicious_activity', name: 'Suspicious Activity' },
  { id: 'account_lockout', name: 'Account Lockout' },
  { id: 'permission_escalation', name: 'Permission Escalation' },
  { id: 'data_exfiltration', name: 'Data Exfiltration' },
];

/**
 * Severity choices for filter
 */
const severityChoices = [
  { id: 'low', name: 'Low' },
  { id: 'medium', name: 'Medium' },
  { id: 'high', name: 'High' },
  { id: 'critical', name: 'Critical' },
];

/**
 * Date preset choices for quick filtering
 */
type DatePreset = 'all' | 'hour' | 'day' | 'week';

/**
 * Filters for security event list - clean filter bar integration
 */
const SecurityEventFilters = [
  <TextInput
    key="id"
    source="id"
    label="Event ID"
    resettable
    sx={{ minWidth: 100 }}
  />,
  <SelectInput
    key="eventType"
    source="eventType"
    label="Event Type"
    choices={eventTypeChoices}
    alwaysOn
    sx={{ minWidth: 180 }}
  />,
  <SelectInput
    key="severity"
    source="severity"
    label="Severity"
    choices={severityChoices}
    alwaysOn
    sx={{ minWidth: 120 }}
  />,
  <TextInput
    key="ipAddress"
    source="ipAddress"
    label="IP Address"
    resettable
    sx={{ minWidth: 140 }}
  />,
  <BooleanInput
    key="resolved"
    source="resolved"
    label="Show Resolved"
    defaultValue={false}
    sx={{ minWidth: 140 }}
  />,
  <TextInput
    key="userId"
    source="userId"
    label="User ID"
    resettable
    sx={{ minWidth: 100 }}
  />,
];

/**
 * Custom list actions toolbar with date presets
 */
const SecurityEventListActions: React.FC = () => {
  const { filterValues, setFilters, displayedFilters } = useListContext();
  const refresh = useRefresh();
  const [datePreset, setDatePreset] = useState<DatePreset>('all');
  const theme = useTheme();

  const handleDatePresetChange = useCallback(
    (_event: React.MouseEvent<HTMLElement>, newPreset: DatePreset | null) => {
      if (!newPreset) return;
      setDatePreset(newPreset);

      const now = new Date();
      let dateFrom: string | undefined;

      switch (newPreset) {
        case 'hour':
          dateFrom = new Date(now.getTime() - 60 * 60 * 1000).toISOString();
          break;
        case 'day':
          dateFrom = new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
          break;
        case 'week':
          dateFrom = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000).toISOString();
          break;
        case 'all':
        default:
          dateFrom = undefined;
      }

      setFilters(
        { ...filterValues, dateFrom },
        displayedFilters
      );
    },
    [filterValues, setFilters, displayedFilters]
  );

  return (
    <TopToolbar
      sx={{
        gap: 2,
        alignItems: 'center',
        flexWrap: 'wrap',
        py: 1.5,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          px: 1.5,
          py: 0.5,
          borderRadius: 2,
          backgroundColor: alpha(theme.palette.background.default, 0.6),
          border: '1px solid',
          borderColor: 'divider',
        }}
      >
        <AccessTimeIcon sx={{ fontSize: 18, color: 'text.secondary' }} />
        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
          Time Range:
        </Typography>
        <ToggleButtonGroup
          value={datePreset}
          exclusive
          onChange={handleDatePresetChange}
          size="small"
          sx={{
            '& .MuiToggleButton-root': {
              py: 0.5,
              px: 1.5,
              fontSize: '0.75rem',
              fontWeight: 600,
              borderRadius: '6px !important',
              border: 'none',
              color: 'text.secondary',
              '&.Mui-selected': {
                backgroundColor: alpha(theme.palette.primary.main, 0.15),
                color: 'primary.main',
                '&:hover': {
                  backgroundColor: alpha(theme.palette.primary.main, 0.25),
                },
              },
            },
          }}
        >
          <ToggleButton value="all">All Time</ToggleButton>
          <ToggleButton value="hour">Last Hour</ToggleButton>
          <ToggleButton value="day">Last Day</ToggleButton>
          <ToggleButton value="week">Last Week</ToggleButton>
        </ToggleButtonGroup>
      </Paper>

      <Box sx={{ flex: 1 }} />

      <Tooltip title="Refresh">
        <IconButton onClick={() => refresh()} size="small">
          <RefreshIcon />
        </IconButton>
      </Tooltip>
      <FilterButton />
      <ExportButton />
    </TopToolbar>
  );
};

/**
 * Severity configuration with colors and icons
 */
const severityConfig: Record<
  SecuritySeverity,
  { color: 'error' | 'warning' | 'info' | 'default'; icon: React.ReactNode; label: string }
> = {
  critical: { color: 'error', icon: <ErrorIcon sx={{ fontSize: 16 }} />, label: 'CRITICAL' },
  high: { color: 'warning', icon: <WarningAmberIcon sx={{ fontSize: 16 }} />, label: 'HIGH' },
  medium: { color: 'info', icon: <InfoIcon sx={{ fontSize: 16 }} />, label: 'MEDIUM' },
  low: { color: 'default', icon: <CheckCircleIcon sx={{ fontSize: 16 }} />, label: 'LOW' },
};

/**
 * Severity badge with icon
 */
const SeverityBadge: React.FC<{ severity: SecuritySeverity }> = ({ severity }) => {
  const config = severityConfig[severity] || severityConfig.low;
  const theme = useTheme();

  return (
    <Chip
      icon={config.icon as React.ReactElement}
      label={config.label}
      color={config.color}
      size="small"
      sx={{
        fontWeight: 700,
        fontSize: '0.7rem',
        letterSpacing: '0.03em',
        borderRadius: '6px',
        height: 26,
        '& .MuiChip-icon': {
          marginLeft: '6px',
        },
        ...(severity === 'critical' && {
          animation: 'pulse 2s ease-in-out infinite',
          '@keyframes pulse': {
            '0%, 100%': { boxShadow: `0 0 0 0 ${alpha(theme.palette.error.main, 0.4)}` },
            '50%': { boxShadow: `0 0 0 4px ${alpha(theme.palette.error.main, 0)}` },
          },
        }),
      }}
    />
  );
};

/**
 * Event type display with icon
 */
const eventTypeConfig: Record<SecurityEventType, { icon: React.ReactNode; label: string }> = {
  failed_login: { icon: <PersonIcon sx={{ fontSize: 14 }} />, label: 'Failed Login' },
  unauthorized_access: { icon: <SecurityIcon sx={{ fontSize: 14 }} />, label: 'Unauthorized Access' },
  suspicious_activity: { icon: <WarningAmberIcon sx={{ fontSize: 14 }} />, label: 'Suspicious Activity' },
  account_lockout: { icon: <PersonIcon sx={{ fontSize: 14 }} />, label: 'Account Lockout' },
  permission_escalation: { icon: <SecurityIcon sx={{ fontSize: 14 }} />, label: 'Permission Escalation' },
  data_exfiltration: { icon: <ErrorIcon sx={{ fontSize: 14 }} />, label: 'Data Exfiltration' },
};

const EventTypeBadge: React.FC<{ eventType: SecurityEventType }> = ({ eventType }) => {
  const config = eventTypeConfig[eventType] || { icon: <SecurityIcon sx={{ fontSize: 14 }} />, label: eventType };
  const theme = useTheme();

  return (
    <Box
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 0.75,
        px: 1.25,
        py: 0.5,
        borderRadius: '6px',
        backgroundColor: alpha(theme.palette.text.primary, 0.04),
        border: '1px solid',
        borderColor: alpha(theme.palette.divider, 0.5),
      }}
    >
      {config.icon}
      <Typography variant="body2" sx={{ fontWeight: 500, fontSize: '0.8rem' }}>
        {config.label}
      </Typography>
    </Box>
  );
};

/**
 * Resolved status indicator
 */
const ResolvedStatus: React.FC<{ resolved: boolean }> = ({ resolved }) => {
  const theme = useTheme();

  return (
    <Box
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 0.5,
        px: 1,
        py: 0.25,
        borderRadius: '4px',
        backgroundColor: resolved
          ? alpha(theme.palette.success.main, 0.1)
          : alpha(theme.palette.warning.main, 0.1),
      }}
    >
      <Box
        sx={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          backgroundColor: resolved ? 'success.main' : 'warning.main',
        }}
      />
      <Typography
        variant="caption"
        sx={{
          fontWeight: 600,
          color: resolved ? 'success.main' : 'warning.main',
        }}
      >
        {resolved ? 'Resolved' : 'Active'}
      </Typography>
    </Box>
  );
};

/**
 * Remediation suggestions based on event type
 */
const getRemediationSuggestions = (event: SecurityEvent): string[] => {
  const suggestions: Record<SecurityEventType, string[]> = {
    failed_login: [
      'Verify if this is a legitimate user who forgot their password',
      'Check if the IP address matches known user locations',
      'Consider implementing rate limiting for failed login attempts',
      'Review account for any suspicious activity patterns',
      'If repeated failures, consider temporary account lockout',
    ],
    unauthorized_access: [
      'Immediately review the user\'s access permissions',
      'Check if the access attempt was made during normal working hours',
      'Verify the resource being accessed and its sensitivity level',
      'Consider revoking access tokens and forcing re-authentication',
      'Document the incident for compliance purposes',
    ],
    suspicious_activity: [
      'Analyze the pattern of requests from this source',
      'Cross-reference with other security events from the same IP',
      'Check for any data exfiltration attempts',
      'Consider adding the IP to a watchlist',
      'Review related user accounts for compromise indicators',
    ],
    account_lockout: [
      'Verify the lockout was triggered by security policies',
      'Contact the user to confirm if they were attempting to login',
      'Check for brute force attack patterns',
      'Review unlock procedures and ensure they are secure',
      'Consider implementing progressive delays on repeated attempts',
    ],
    permission_escalation: [
      'URGENT: Review all recent privilege changes',
      'Check if the user legitimately requested elevated access',
      'Audit all actions taken with elevated permissions',
      'Consider immediate permission revocation pending investigation',
      'Review role-based access control configurations',
    ],
    data_exfiltration: [
      'CRITICAL: Assess the scope and type of data potentially exposed',
      'Initiate incident response procedures immediately',
      'Preserve all logs and evidence for forensic analysis',
      'Consider blocking the source IP at the firewall level',
      'Prepare breach notification if personal data is involved',
      'Engage legal and compliance teams as necessary',
    ],
  };

  return suggestions[event.eventType] || [
    'Review the event details carefully',
    'Check for related events from the same source',
    'Document the incident for future reference',
  ];
};

/**
 * Event detail modal dialog
 */
interface SecurityEventDialogProps {
  event: SecurityEvent | null;
  open: boolean;
  onClose: () => void;
}

const SecurityEventDialog: React.FC<SecurityEventDialogProps> = ({ event, open, onClose }) => {
  const theme = useTheme();

  if (!event) return null;

  const suggestions = getRemediationSuggestions(event);
  const severityConf = severityConfig[event.severity];

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 3,
          overflow: 'hidden',
          backgroundImage: 'none',
        },
      }}
    >
      {/* Header with severity indicator */}
      <Box
        sx={{
          backgroundColor:
            event.severity === 'critical'
              ? alpha(theme.palette.error.main, 0.1)
              : event.severity === 'high'
              ? alpha(theme.palette.warning.main, 0.1)
              : alpha(theme.palette.primary.main, 0.05),
          borderBottom: '1px solid',
          borderColor: 'divider',
          px: 3,
          py: 2,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <SecurityIcon
              sx={{
                fontSize: 32,
                color: severityConf.color === 'default' ? 'text.secondary' : `${severityConf.color}.main`,
              }}
            />
            <Box>
              <Typography variant="h6" sx={{ fontWeight: 700, mb: 0.5 }}>
                Security Event #{event.id}
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                <SeverityBadge severity={event.severity} />
                <ResolvedStatus resolved={event.resolved} />
              </Box>
            </Box>
          </Box>
          <IconButton onClick={onClose} size="small">
            <CloseIcon />
          </IconButton>
        </Box>
      </Box>

      <DialogContent sx={{ p: 3 }}>
        {/* Event Type */}
        <Box sx={{ mb: 3 }}>
          <EventTypeBadge eventType={event.eventType} />
        </Box>

        {/* Details Grid */}
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' },
            gap: 2,
            mb: 3,
          }}
        >
          {/* Time */}
          <Paper
            elevation={0}
            sx={{
              p: 2,
              borderRadius: 2,
              backgroundColor: alpha(theme.palette.background.default, 0.5),
              border: '1px solid',
              borderColor: 'divider',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <AccessTimeIcon sx={{ fontSize: 18, color: 'text.secondary' }} />
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                OCCURRED AT
              </Typography>
            </Box>
            <Typography variant="body1" sx={{ fontWeight: 500 }}>
              {new Date(event.createdAt).toLocaleString('en-US', {
                weekday: 'short',
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
              })}
            </Typography>
          </Paper>

          {/* IP Address */}
          <Paper
            elevation={0}
            sx={{
              p: 2,
              borderRadius: 2,
              backgroundColor: alpha(theme.palette.background.default, 0.5),
              border: '1px solid',
              borderColor: 'divider',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <LocationOnIcon sx={{ fontSize: 18, color: 'text.secondary' }} />
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                IP ADDRESS
              </Typography>
            </Box>
            <Typography
              variant="body1"
              sx={{ fontFamily: '"JetBrains Mono", "Fira Code", monospace', fontWeight: 500 }}
            >
              {event.ipAddress || '—'}
            </Typography>
          </Paper>

          {/* User */}
          <Paper
            elevation={0}
            sx={{
              p: 2,
              borderRadius: 2,
              backgroundColor: alpha(theme.palette.background.default, 0.5),
              border: '1px solid',
              borderColor: 'divider',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <PersonIcon sx={{ fontSize: 18, color: 'text.secondary' }} />
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                USER
              </Typography>
            </Box>
            {event.user ? (
              <Box>
                <Typography variant="body1" sx={{ fontWeight: 500 }}>
                  {event.user.email}
                </Typography>
                {event.user.firstName && event.user.lastName && (
                  <Typography variant="body2" color="text.secondary">
                    {event.user.firstName} {event.user.lastName}
                  </Typography>
                )}
              </Box>
            ) : (
              <Typography variant="body1" color="text.secondary">
                —
              </Typography>
            )}
          </Paper>

          {/* User Agent */}
          <Paper
            elevation={0}
            sx={{
              p: 2,
              borderRadius: 2,
              backgroundColor: alpha(theme.palette.background.default, 0.5),
              border: '1px solid',
              borderColor: 'divider',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
              <DevicesIcon sx={{ fontSize: 18, color: 'text.secondary' }} />
              <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                USER AGENT
              </Typography>
            </Box>
            <Typography
              variant="body2"
              sx={{
                fontFamily: '"JetBrains Mono", "Fira Code", monospace',
                fontSize: '0.75rem',
                wordBreak: 'break-word',
                whiteSpace: 'normal',
              }}
            >
              {event.userAgent || '—'}
            </Typography>
          </Paper>
        </Box>

        {/* Event Details JSON */}
        {event.details && Object.keys(event.details).length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5 }}>
              Event Details
            </Typography>
            <Paper
              elevation={0}
              sx={{
                p: 2,
                borderRadius: 2,
                backgroundColor: alpha(theme.palette.background.default, 0.8),
                border: '1px solid',
                borderColor: 'divider',
                fontFamily: '"JetBrains Mono", "Fira Code", monospace',
                fontSize: '0.8rem',
                overflowX: 'auto',
              }}
            >
              <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                {JSON.stringify(event.details, null, 2)}
              </pre>
            </Paper>
          </Box>
        )}

        <Divider sx={{ my: 3 }} />

        {/* Remediation Suggestions */}
        <Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
            <TipsAndUpdatesIcon sx={{ color: 'warning.main' }} />
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Recommended Actions
            </Typography>
          </Box>
          <Alert
            severity={
              event.severity === 'critical' || event.severity === 'high'
                ? 'warning'
                : 'info'
            }
            sx={{ mb: 2, borderRadius: 2 }}
          >
            <AlertTitle sx={{ fontWeight: 600 }}>
              {event.severity === 'critical'
                ? 'Critical Priority - Immediate Action Required'
                : event.severity === 'high'
                ? 'High Priority - Prompt Investigation Needed'
                : 'Review and Document'}
            </AlertTitle>
            Based on the event type and severity, consider the following actions:
          </Alert>
          <Stack spacing={1.5}>
            {suggestions.map((suggestion, index) => (
              <Paper
                key={index}
                elevation={0}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  backgroundColor: alpha(theme.palette.background.default, 0.5),
                  border: '1px solid',
                  borderColor: 'divider',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: 1.5,
                }}
              >
                <Box
                  sx={{
                    minWidth: 24,
                    height: 24,
                    borderRadius: '50%',
                    backgroundColor: alpha(theme.palette.primary.main, 0.1),
                    color: 'primary.main',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 700,
                    fontSize: '0.75rem',
                  }}
                >
                  {index + 1}
                </Box>
                <Typography variant="body2" sx={{ lineHeight: 1.6 }}>
                  {suggestion}
                </Typography>
              </Paper>
            ))}
          </Stack>
        </Box>

        {/* Resolution Info */}
        {event.resolved && event.resolvedBy && (
          <>
            <Divider sx={{ my: 3 }} />
            <Box>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1.5, color: 'success.main' }}>
                Resolution Details
              </Typography>
              <Paper
                elevation={0}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  backgroundColor: alpha(theme.palette.success.main, 0.05),
                  border: '1px solid',
                  borderColor: alpha(theme.palette.success.main, 0.2),
                }}
              >
                <Typography variant="body2">
                  Resolved by <strong>{event.resolvedBy.email}</strong>
                  {event.resolvedAt && (
                    <> on {new Date(event.resolvedAt).toLocaleString()}</>
                  )}
                </Typography>
              </Paper>
            </Box>
          </>
        )}
      </DialogContent>

      <DialogActions sx={{ px: 3, py: 2, borderTop: '1px solid', borderColor: 'divider' }}>
        <Button onClick={onClose} variant="outlined" sx={{ borderRadius: 2 }}>
          Close
        </Button>
        {!event.resolved && (
          <Button
            variant="contained"
            color="primary"
            sx={{ borderRadius: 2, fontWeight: 600 }}
            onClick={() => {
              // TODO: Implement mark as resolved functionality
              onClose();
            }}
          >
            Mark as Resolved
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
};

/**
 * Custom Datagrid row component that adds severity class
 */
const SecurityDatagrid: React.FC<{ children: React.ReactNode; onRowClick: (record: SecurityEvent) => void }> = ({
  children,
  onRowClick,
}) => {
  return (
    <Datagrid
      rowClick={(id, resource, record) => {
        onRowClick(record as unknown as SecurityEvent);
        return false; // Prevent default navigation
      }}
      bulkActionButtons={false}
      rowSx={(record: SecurityEvent) => ({
        ...(record.severity === 'critical' && {
          backgroundColor: 'rgba(211, 47, 47, 0.03)',
        }),
        ...(record.severity === 'high' && {
          backgroundColor: 'rgba(237, 108, 2, 0.02)',
        }),
      })}
    >
      {children}
    </Datagrid>
  );
};

/**
 * Security Event List Component - Redesigned
 *
 * Features:
 * - Scrollable table (horizontal and vertical) with sticky headers
 * - All columns sortable
 * - Comprehensive filtering with date range presets
 * - Elegant popup modal with event details and remediation suggestions
 * - Severity-based visual hierarchy
 * - Clean, professional security operations aesthetic
 */
export const SecurityEventList: React.FC = () => {
  const [selectedEvent, setSelectedEvent] = useState<SecurityEvent | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  useFixLayoutOverflow();

  const handleRowClick = useCallback((record: SecurityEvent) => {
    setSelectedEvent(record);
    setDialogOpen(true);
  }, []);

  const handleDialogClose = useCallback(() => {
    setDialogOpen(false);
    setSelectedEvent(null);
  }, []);

  return (
    <>
      <List
        filters={SecurityEventFilters}
        actions={<SecurityEventListActions />}
        sort={{ field: 'createdAt', order: 'DESC' }}
        perPage={25}
        title="Security Events"
        sx={{
          '& .RaList-content': {
            boxShadow: 'none',
          },
        }}
      >
        <ScrollableTableWrapper>
          <SecurityDatagrid onRowClick={handleRowClick}>
            <FunctionField
              source="id"
              label="Event ID"
              sortable={true}
              render={(record: SecurityEvent) => (
                <Typography
                  variant="body2"
                  sx={{
                    fontFamily: '"JetBrains Mono", "Fira Code", monospace',
                    fontWeight: 600,
                    fontSize: '0.8rem',
                  }}
                >
                  #{record.id}
                </Typography>
              )}
            />
            <FunctionField
              source="eventType"
              label="Event Type"
              sortable={true}
              render={(record: SecurityEvent) => <EventTypeBadge eventType={record.eventType} />}
            />
            <FunctionField
              source="severity"
              label="Severity"
              sortable={true}
              render={(record: SecurityEvent) => <SeverityBadge severity={record.severity} />}
            />
            <FunctionField
              source="user.email"
              label="User"
              sortable={true}
              render={(record: SecurityEvent) => {
                if (!record.user) {
                  return (
                    <Typography variant="body2" color="text.disabled">
                      —
                    </Typography>
                  );
                }
                return (
                  <Box>
                    <Typography variant="body2" sx={{ fontWeight: 500 }}>
                      {record.user.email}
                    </Typography>
                    {record.user.firstName && record.user.lastName && (
                      <Typography variant="caption" color="text.secondary">
                        {record.user.firstName} {record.user.lastName}
                      </Typography>
                    )}
                  </Box>
                );
              }}
            />
            <FunctionField
              source="ipAddress"
              label="IP Address"
              sortable={true}
              render={(record: SecurityEvent) => (
                <Typography
                  variant="body2"
                  sx={{
                    fontFamily: '"JetBrains Mono", "Fira Code", monospace',
                    fontSize: '0.8rem',
                  }}
                >
                  {record.ipAddress || '—'}
                </Typography>
              )}
            />
            <FunctionField
              source="resolved"
              label="Status"
              sortable={true}
              render={(record: SecurityEvent) => <ResolvedStatus resolved={record.resolved} />}
            />
            <DateField
              source="createdAt"
              label="Occurred At"
              showTime
              sortable={true}
              options={{
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
              }}
            />
          </SecurityDatagrid>
        </ScrollableTableWrapper>
      </List>

      {/* Event Detail Dialog */}
      <SecurityEventDialog event={selectedEvent} open={dialogOpen} onClose={handleDialogClose} />
    </>
  );
};
