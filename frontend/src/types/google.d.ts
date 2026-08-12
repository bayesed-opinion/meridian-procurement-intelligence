declare namespace google {
  namespace accounts {
    namespace id {
      function initialize(config: InitializeConfig): void
      function prompt(callback?: (notification: PromptMomentNotification) => void): void
      function disableAutoSelect(): void
      function renderButton(parent: HTMLElement, options: RenderButtonOptions): void

      interface InitializeConfig {
        client_id: string
        callback: (response: CredentialResponse) => void
      }

      interface CredentialResponse {
        credential: string
        clientId: string
        select_by: string
      }

      interface PromptMomentNotification {
        isDisplayMoment(): boolean
        isDisplayed(): boolean
        isNotDisplayed(): boolean
        getNotDisplayedReason(): string
        isSkippedMoment(): boolean
        getSkippedReason(): string
        isDismissedMoment(): boolean
        getDismissedReason(): string
      }

      interface RenderButtonOptions {
        type?: 'standard' | 'icon'
        theme?: 'outline' | 'filled_blue' | 'filled_black'
        size?: 'large' | 'medium' | 'small'
        text?: 'signin_with' | 'signup_with' | 'continue_with' | 'signin'
        shape?: 'rectangular' | 'pill' | 'circle' | 'square'
        logo_alignment?: 'left' | 'center'
        width?: string
        locale?: string
      }
    }
  }
}
