; PlanMark: "Open with" registration for PDFs, per user (HKCU) only.
; It never changes the default value of .pdf, so PlanMark shows under "Open with" and in Default apps
; but never makes itself the default PDF program. The uninstaller removes every key added here.

!macro customInstall
  WriteRegStr HKCU "Software\Classes\PlanMark.pdf" "" "PDF Document"
  WriteRegStr HKCU "Software\Classes\PlanMark.pdf\DefaultIcon" "" "$INSTDIR\PlanMark.exe,0"
  WriteRegStr HKCU "Software\Classes\PlanMark.pdf\shell\open\command" "" '"$INSTDIR\PlanMark.exe" "%1"'
  WriteRegStr HKCU "Software\Classes\.pdf\OpenWithProgids" "PlanMark.pdf" ""
  WriteRegStr HKCU "Software\Classes\Applications\PlanMark.exe" "FriendlyAppName" "PlanMark"
  WriteRegStr HKCU "Software\Classes\Applications\PlanMark.exe\SupportedTypes" ".pdf" ""
  WriteRegStr HKCU "Software\Classes\Applications\PlanMark.exe\shell\open\command" "" '"$INSTDIR\PlanMark.exe" "%1"'
  WriteRegStr HKCU "Software\PlanMark\Capabilities" "ApplicationName" "PlanMark"
  WriteRegStr HKCU "Software\PlanMark\Capabilities" "ApplicationDescription" "PDF markup and takeoff"
  WriteRegStr HKCU "Software\PlanMark\Capabilities\FileAssociations" ".pdf" "PlanMark.pdf"
  WriteRegStr HKCU "Software\RegisteredApplications" "PlanMark" "Software\PlanMark\Capabilities"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
!macroend

!macro customUnInstall
  DeleteRegKey HKCU "Software\Classes\PlanMark.pdf"
  DeleteRegValue HKCU "Software\Classes\.pdf\OpenWithProgids" "PlanMark.pdf"
  DeleteRegKey HKCU "Software\Classes\Applications\PlanMark.exe"
  DeleteRegKey HKCU "Software\PlanMark\Capabilities"
  DeleteRegKey /ifempty HKCU "Software\PlanMark"
  DeleteRegValue HKCU "Software\RegisteredApplications" "PlanMark"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
!macroend
