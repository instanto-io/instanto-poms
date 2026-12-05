# Async support

TeaVM 0.17 compiles without coroutines unless asked, so a program that reaches
`Thread.sleep`, `Object.wait`, `JSPromise.await` or another `@Async` method
fails to compile, naming the method and how it is reached. The TeaVM parent
leaves async off; Sarto's application and service parents turn it on, because
Sarto services wait for calls by suspending. A TeaVM test that suspends needs
`@org.teavm.junit.AsyncEnabled` on its class or method.
