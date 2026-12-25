import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { savePushSubscription, sendTestPush } from '../api'
import { currentSubscription, disablePush, enablePush, pushSupport } from '../lib/push'

const HELP = {
  'needs-https': 'Alerts need a secure address. Open Chatwire at an address that starts with https://.',
  'needs-home-screen':
    'On iPhone and iPad, tap Share, then Add to Home Screen. Open Chatwire from there and come back to this page.',
  unsupported: 'This browser does not support web alerts.',
}

export function PushAlertsControl() {
  const qc = useQueryClient()
  const support = pushSupport()
  const { data: endpoint, isLoading } = useQuery({
    queryKey: ['push-subscription'],
    queryFn: async () => {
      const sub = await currentSubscription()
      // Register again in case the server lost its copy.
      if (sub) await savePushSubscription(sub.toJSON()).catch(() => {})
      return sub?.endpoint ?? null
    },
    enabled: support === 'ok',
  })
  const toggle = useMutation({
    mutationFn: async () => {
      if (endpoint) await disablePush()
      else await enablePush()
    },
    onError: (e: Error) => toast.error(e.message || 'Could not change alerts.'),
    onSettled: () => qc.invalidateQueries({ queryKey: ['push-subscription'] }),
  })
  const test = useMutation({
    mutationFn: sendTestPush,
    onSuccess: () => toast.success('Test alert sent.'),
    onError: () => toast.error('The test alert could not be sent.'),
  })

  return (
    <div>
      <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-1">
        Alerts on this device
      </p>
      {support !== 'ok' ? (
        <p className="text-xs text-muted-foreground">{HELP[support]}</p>
      ) : (
        <>
          <p className="text-xs text-muted-foreground mb-2">
            Get an alert for new messages, even when Chatwire is closed.
          </p>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant={endpoint ? 'outline' : 'default'}
              disabled={isLoading || toggle.isPending}
              onClick={() => toggle.mutate()}
            >
              {endpoint ? 'Turn off alerts' : 'Turn on alerts'}
            </Button>
            {endpoint && (
              <Button
                size="sm"
                variant="outline"
                disabled={test.isPending}
                onClick={() => test.mutate(endpoint)}
              >
                Send test alert
              </Button>
            )}
          </div>
        </>
      )}
    </div>
  )
}
