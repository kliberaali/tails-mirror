Given /^.* stuff$/ do
  next
end

Then /^I get an unknown failure$/ do
  raise 'Something randomly failed'
end

Then /^I get a known failure for issue #(\d+)$/ do |issue|
  test_suite_bug("Issue ##{issue}: this is a known failure")
end
