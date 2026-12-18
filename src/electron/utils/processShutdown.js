async function stopManagedProcess(child, label) {
  if (!child) return;

  if (
    child.exitCode !== null ||
    child.signalCode !== null
  ) {
    return;
  }

  await new Promise((resolve, reject) => {
    let graceTimer;
    let finalTimer;
    let settled = false;

    function finish(error) {
      if (settled) return;
      settled = true;

      clearTimeout(graceTimer);
      clearTimeout(finalTimer);

      child.removeListener('exit', onExit);
      child.removeListener('error', onError);

      if (error) {
        reject(error);
      } else {
        resolve();
      }
    }

    function onExit() {
      finish();
    }

    function onError(error) {
      finish(error);
    }

    child.once('exit', onExit);
    child.once('error', onError);

    graceTimer = setTimeout(() => {
      console.warn(
        `[NOVA Shutdown] ${label} exceeded grace period.`
      );

      finalTimer = setTimeout(() => {
        finish(new Error(
          `${label} termination could not be confirmed.`
        ));
      }, 5000);

      try {
        child.kill('SIGKILL');
      } catch (error) {
        finish(error);
      }
    }, 10000);

    try {
      child.kill('SIGTERM');
    } catch (error) {
      finish(error);
    }
  });

  console.log(
    `[NOVA Shutdown] ${label} process terminated.`
  );
}

module.exports = { stopManagedProcess };
